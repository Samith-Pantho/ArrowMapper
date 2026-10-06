#!/usr/bin/env python3
"""Single-command deployment: bring the stack up with one command, repeatedly.

The claim is that the whole system comes up with ``docker compose up -d`` and
reaches a healthy state with its ontology provisioned, without manual steps. Ten
*clean* runs (``down --volumes`` first, so nothing pre-exists) and ten *restart*
runs (``down`` keeping volumes, then ``up -d`` again) are timed from the single
``up`` command to every service healthy, and each records:

* that all four services report healthy (four of four);
* that the backend's own log shows the ontology provisioning completed -- "PCA RDL
  ontology loaded" on a clean run, "already loaded" on a restart -- because the
  backend's health endpoint answers "ok" without ever checking GraphDB, so the log
  is the real signal that the ontology is usable and not merely that containers are up;
* a functional output (the sorted PCA equipment-class IRIs the application serves
  to an administrator), so the clean reruns can be compared for agreement;
* the exact image identifiers of the four containers.

The stack is the validation Compose file in a project of its own, on its own ports,
so this study never touches the ordinary application. It runs last, after every
other study, because it deliberately tears the stack down and rebuilds it.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable, Mapping

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
REPO_ROOT = EVALUATION_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.evidence import parse_sha256_manifest, write_evidence
from validation.common.metrics import median_and_iqr
from validation.seed_test_data import ApiClient, load_fixture_config, login, seed_validation_fixtures

OUTPUT_ROOT = PACKAGE_ROOT / "outputs" / "supporting"
COMPOSE_FILE = EVALUATION_ROOT / "docker-compose.validation.yml"
PROJECT = "arrowmapper-validation-deploy"
SUFFIX = "_deploy"
PORTS = {
    "ARROWMAPPER_VALIDATION_POSTGRES_PORT": "55502",
    "ARROWMAPPER_VALIDATION_GRAPHDB_PORT": "7370",
    "ARROWMAPPER_VALIDATION_BACKEND_PORT": "8170",
    "ARROWMAPPER_VALIDATION_FRONTEND_PORT": "5170",
}
SERVICES = {
    "PostgreSQL": f"arrow_mapper_validation_test_db{SUFFIX}",
    "GraphDB": f"arrow_mapper_validation_test_graphdb{SUFFIX}",
    "FastAPI backend": f"arrow_mapper_validation_test_backend{SUFFIX}",
    "React frontend": f"arrow_mapper_validation_test_frontend{SUFFIX}",
}
BACKEND = SERVICES["FastAPI backend"]
LOADED = "PCA RDL ontology loaded"
ALREADY = "PCA RDL ontology already loaded"
FAILED = ("GraphDB auto-provisioning failed", "Skipping GraphDB auto-provisioning")
STARTED = "ArrowMapper API started successfully."
RUNS = 10
UP_TIMEOUT_SECONDS = 600
PROVISION_TIMEOUT_SECONDS = 240

Runner = Callable[..., "subprocess.CompletedProcess[str]"]


def environment() -> dict[str, str]:
    values = dict(os.environ)
    values.update(PORTS)
    values["ARROWMAPPER_VALIDATION_NAME_SUFFIX"] = SUFFIX
    return values


def run(command: list[str], *, timeout: float = 120.0) -> "subprocess.CompletedProcess[str]":
    return subprocess.run(
        command, capture_output=True, text=True, timeout=timeout, check=False, env=environment(), cwd=EVALUATION_ROOT
    )


def compose(*arguments: str) -> list[str]:
    return ["docker", "compose", "-p", PROJECT, "-f", str(COMPOSE_FILE), "--profile", "validation", *arguments]


def service_health(runner: Runner = run) -> dict[str, str]:
    result = {}
    for label, container in SERVICES.items():
        inspected = runner(["docker", "inspect", "--format", "{{.State.Health.Status}}", container], timeout=30)
        result[label] = inspected.stdout.strip() if inspected.returncode == 0 else "missing"
    return result


def image_ids(runner: Runner = run) -> dict[str, str]:
    result = {}
    for label, container in SERVICES.items():
        inspected = runner(["docker", "inspect", "--format", "{{.Image}}", container], timeout=30)
        result[label] = inspected.stdout.strip() if inspected.returncode == 0 else ""
    return result


def classify_provisioning(log_text: str) -> str:
    """Read the backend log the way the deployment contract defines the outcome."""
    if any(marker in log_text for marker in FAILED):
        return "failed"
    if LOADED in log_text:
        return "loaded"
    if ALREADY in log_text and STARTED in log_text:
        return "already_loaded"
    return "not_seen"


def await_provisioning(runner: Runner = run, *, timeout: float = PROVISION_TIMEOUT_SECONDS) -> str:
    deadline = time.monotonic() + timeout
    outcome = "not_seen"
    while time.monotonic() < deadline:
        logs = runner(["docker", "logs", BACKEND], timeout=60)
        outcome = classify_provisioning((logs.stdout or "") + (logs.stderr or ""))
        if outcome != "not_seen":
            return outcome
        time.sleep(3)
    return outcome


def functional_digest() -> dict[str, Any]:
    """Seed the fixtures and fingerprint what the application serves to an administrator."""
    base_url = f"http://localhost:{PORTS['ARROWMAPPER_VALIDATION_BACKEND_PORT']}"
    client = ApiClient(base_url, timeout=60.0)
    config = load_fixture_config()
    seed_validation_fixtures(client, config)
    account = next(
        item for company in config["companies"] if company["company_name"] == "Company A"
        for item in company["accounts"] if item["role"] == "admin"
    )
    token = login(client, account["email"], account["password"])
    _, payload = client.request("GET", "/api/v1/ontology/pca-rdl/classes", token=token)
    uris = sorted(item["uri"] for item in payload["pca_classes"])
    return {
        "class_count": len(uris),
        "classes_sha256": hashlib.sha256("\n".join(uris).encode("utf-8")).hexdigest(),
    }


def one_cycle(kind: str, number: int, *, build: bool = False) -> dict[str, Any]:
    down = run(compose("down", *(["--volumes", "--remove-orphans"] if kind == "clean" else [])), timeout=300)
    started = time.monotonic()
    up = run(
        compose("up", "-d", *(["--build"] if build else []), "--wait", "--wait-timeout", str(UP_TIMEOUT_SECONDS)),
        timeout=UP_TIMEOUT_SECONDS + 900 if build else UP_TIMEOUT_SECONDS + 120,
    )
    elapsed = time.monotonic() - started
    health = service_health()
    provisioning = await_provisioning() if up.returncode == 0 else "not_attempted"
    functional: dict[str, Any] = {}
    error = ""
    if up.returncode == 0 and provisioning in {"loaded", "already_loaded"}:
        try:
            functional = functional_digest()
        except Exception as exc:  # a service that is healthy but unusable is a result, not a crash
            error = f"{type(exc).__name__}: {exc}"
    return {
        "kind": kind, "run": number, "built": build, "down_exit_code": down.returncode,
        "up_exit_code": up.returncode, "seconds_to_healthy": round(elapsed, 1),
        "services_healthy": sum(status == "healthy" for status in health.values()),
        "service_health": health, "provisioning": provisioning, "functional": functional,
        "images": image_ids(), "error": error or (up.stderr.strip()[-400:] if up.returncode else ""),
    }


def judge(cycles: list[dict[str, Any]], runs: int) -> tuple[str, dict[str, Any]]:
    clean = [c for c in cycles if c["kind"] == "clean"]
    restart = [c for c in cycles if c["kind"] == "restart"]

    def ok(cycle: Mapping[str, Any], expected: str) -> bool:
        return (
            cycle["up_exit_code"] == 0 and cycle["services_healthy"] == 4
            and cycle["provisioning"] == expected and bool(cycle["functional"])
        )

    clean_ok = sum(ok(c, "loaded") for c in clean)
    restart_ok = sum(ok(c, "already_loaded") for c in restart)
    fingerprints = {c["functional"].get("classes_sha256") for c in clean if c["functional"]}
    restart_fingerprints = {c["functional"].get("classes_sha256") for c in restart if c["functional"]}
    agree = len(fingerprints) == 1 and (not restart_fingerprints or restart_fingerprints == fingerprints)
    metrics = {
        "runs_per_mode": runs, "clean_runs": len(clean), "restart_runs": len(restart),
        "clean_runs_healthy_and_provisioned": clean_ok, "restart_runs_healthy_and_provisioned": restart_ok,
        "functional_outputs_agree_across_clean_runs": agree,
        "distinct_functional_fingerprints": len(fingerprints | restart_fingerprints),
        "seconds_to_healthy_clean": median_and_iqr([c["seconds_to_healthy"] for c in clean if c["up_exit_code"] == 0])
        if any(c["up_exit_code"] == 0 for c in clean) else None,
        "seconds_to_healthy_restart": median_and_iqr([c["seconds_to_healthy"] for c in restart if c["up_exit_code"] == 0])
        if any(c["up_exit_code"] == 0 for c in restart) else None,
        "services_healthy_every_run": all(c["services_healthy"] == 4 for c in cycles) if cycles else False,
    }
    failed = (clean_ok != len(clean) or restart_ok != len(restart) or not agree) and bool(cycles)
    if failed:
        verdict = "not_supported"
    elif len(clean) < RUNS or len(restart) < RUNS:
        verdict = "pending"
    else:
        verdict = "supported"
    return verdict, metrics


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=RUNS, help="runs per mode; fewer leaves the verdict pending")
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be positive")
    cycles: list[dict[str, Any]] = []
    try:
        for number in range(1, args.runs + 1):
            cycles.append(one_cycle("clean", number, build=(number == 1)))
            print(f"Single-command deployment: clean {number}/{args.runs}: {cycles[-1]['seconds_to_healthy']} s, "
                  f"{cycles[-1]['services_healthy']}/4 healthy, ontology {cycles[-1]['provisioning']}", flush=True)
        for number in range(1, args.runs + 1):
            cycles.append(one_cycle("restart", number))
            print(f"Single-command deployment: restart {number}/{args.runs}: {cycles[-1]['seconds_to_healthy']} s, "
                  f"{cycles[-1]['services_healthy']}/4 healthy, ontology {cycles[-1]['provisioning']}", flush=True)
    finally:
        run(compose("down", "--volumes", "--remove-orphans"), timeout=300)
    verdict, metrics = judge(cycles, args.runs)
    inputs = [
        {"sha256": digest, "path": path}
        for digest, path in parse_sha256_manifest(PACKAGE_ROOT / "inputs" / "manifest.sha256")
    ]
    version = run(["docker", "compose", "version", "--short"], timeout=30)
    engine = run(["docker", "version", "--format", "{{.Server.Version}}"], timeout=30)
    limitations = [
        "The validation Compose file is exercised in a project of its own, not the ordinary application's "
        "docker-compose.yml, so the ordinary application's ports, containers and volumes are never touched.",
        "Only the first clean run builds the images; later clean runs reuse them, so the build time is "
        "recorded once and is not part of the later timings.",
    ]
    if args.runs < RUNS:
        limitations.append(f"Shortened run: {args.runs} runs per mode instead of {RUNS}.")
    write_evidence(
        OUTPUT_ROOT / "single_command_deployment.json", study_id="E-SUPPORTING",
        observations={"cycles": cycles, "ontology_inputs": inputs},
        metrics={
            **metrics,
            "host": {"platform": platform.platform(), "docker_compose": version.stdout.strip(), "docker_engine": engine.stdout.strip()},
            "image_ids_per_service": {
                label: sorted({c["images"].get(label, "") for c in cycles}) for label in SERVICES
            },
            "ontology_input_files": len(inputs),
        },
        verdict_value=verdict, seeds=[], limitations=limitations,
    )
    print(f"Single-command deployment: verdict {verdict}")
    return 1 if verdict == "not_supported" else 0


if __name__ == "__main__":
    raise SystemExit(main())
