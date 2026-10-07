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
  to an administrator), so the reruns can be compared for agreement: ten clean runs
  that each served a different class list would be ten successful deployments of
  ten different systems;
* the exact image identifiers of the four containers.

Like the tenant-isolation study, this one owns its stack: the validation Compose
file in a Compose project, container-name set and port range of its own, so it
never touches the ordinary application or another objective's stack. It runs last
in a full run, because it deliberately tears its stack down and rebuilds it.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
import time
from pathlib import Path
from typing import Any, Mapping

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.evidence import parse_sha256_manifest
from validation.common.metrics import median_and_iqr
from validation.common.supporting import (
    DEPLOYMENT_STACK, await_provisioning, compose_down, compose_up, docker_versions, image_ids,
    require_supporting_environment, service_health, write_supporting,
)
from validation.common.supporting_log import current, eta_text, event, run_logged
from validation.seed_test_data import ApiClient, load_fixture_config, login, seed_validation_fixtures

STUDY = "supporting_single_command_deployment"
STACK = DEPLOYMENT_STACK
RUNS = 10


def functional_digest() -> dict[str, Any]:
    """Seed the fixtures and fingerprint what the application serves to an administrator."""
    client = ApiClient(STACK.api_url, timeout=60.0)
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
    event(f"taking the stack down for a {kind} start", volumes_removed=kind == "clean")
    down = compose_down(STACK, volumes=kind == "clean")
    started = time.monotonic()
    up = compose_up(STACK, build=build)
    elapsed = time.monotonic() - started
    event("reading service health", seconds_to_healthy=round(elapsed, 1))
    health = service_health(STACK)
    event(
        "waiting for the ontology to be provisioned",
        healthy=f"{sum(value == 'healthy' for value in health.values())}/4",
    )
    provisioning = await_provisioning(STACK) if up.returncode == 0 else "not_attempted"
    functional: dict[str, Any] = {}
    error = ""
    if up.returncode == 0 and provisioning in {"loaded", "already_loaded"}:
        try:
            event("fingerprinting the class list the application serves", provisioning=provisioning)
            functional = functional_digest()
        except Exception as exc:  # a service that is healthy but unusable is a result, not a crash
            error = f"{type(exc).__name__}: {exc}"
    return {
        "kind": kind, "run": number, "built": build, "down_exit_code": down.returncode,
        "up_exit_code": up.returncode, "seconds_to_healthy": round(elapsed, 1),
        "services_healthy": sum(status == "healthy" for status in health.values()),
        "service_health": health, "provisioning": provisioning, "functional": functional,
        "images": image_ids(STACK),
        "error": error or (up.stderr.strip()[-400:] if up.returncode else ""),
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
        # Only the first clean run builds the images, so its timing includes the build
        # and is excluded here rather than left to stand out as an unexplained outlier.
        "seconds_to_healthy_clean": median_and_iqr(
            [c["seconds_to_healthy"] for c in clean if c["up_exit_code"] == 0 and not c["built"]]
        ) if any(c["up_exit_code"] == 0 and not c["built"] for c in clean) else None,
        "seconds_to_healthy_restart": median_and_iqr([c["seconds_to_healthy"] for c in restart if c["up_exit_code"] == 0])
        if any(c["up_exit_code"] == 0 for c in restart) else None,
        "seconds_to_healthy_including_build": [
            c["seconds_to_healthy"] for c in cycles if c["built"]
        ],
        "services_healthy_every_run": all(c["services_healthy"] == 4 for c in cycles) if cycles else False,
        "provisioning_outcomes": {
            mode: sorted({c["provisioning"] for c in group})
            for mode, group in (("clean", clean), ("restart", restart)) if group
        },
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
    log = current()
    log.stage("checking_environment")
    guards = require_supporting_environment(STACK)
    cycles: list[dict[str, Any]] = []
    total_runs = 2 * args.runs
    started = time.monotonic()
    try:
        for mode in ("clean", "restart"):
            for number in range(1, args.runs + 1):
                log.stage(
                    f"{mode}_deployment", run=f"{number}/{args.runs}", cycles_done=f"{len(cycles)}/{total_runs}",
                )
                cycles.append(one_cycle(mode, number, build=(mode == "clean" and number == 1)))
                latest = cycles[-1]
                log.progress(
                    cycles_done=f"{len(cycles)}/{total_runs}",
                    healthy_and_provisioned=sum(
                        c["up_exit_code"] == 0 and c["services_healthy"] == 4
                        and c["provisioning"] in {"loaded", "already_loaded"} for c in cycles
                    ),
                    eta=eta_text(len(cycles), total_runs, started),
                )
                print(
                    f"Single-command deployment: {mode} {number}/{args.runs}: "
                    f"{latest['seconds_to_healthy']} s, {latest['services_healthy']}/4 healthy, "
                    f"ontology {latest['provisioning']}",
                    flush=True,
                )
    finally:
        log.stage("removing_stack", project=STACK.project)
        compose_down(STACK, volumes=True)
    log.stage("judging", cycles=len(cycles))
    verdict, metrics = judge(cycles, args.runs)
    inputs = [
        {"sha256": digest, "path": path}
        for digest, path in parse_sha256_manifest(PACKAGE_ROOT / "inputs" / "manifest.sha256")
    ]
    limitations = [
        "The validation Compose file is exercised in a Compose project, container-name set and port "
        "range of its own, not the ordinary application's docker-compose.yml, so the ordinary "
        "application's ports, containers and volumes are never touched.",
        "Only the first clean run builds the images; later clean runs reuse them, so the build time "
        "is recorded once, reported separately and excluded from the reported timings.",
        "The timings measure one host with one Docker Engine and Compose version, so they say "
        "nothing about other hosts or about production operation, and they are not a performance result.",
        "Healthy is not provisioned: the backend's health endpoint answers without asking GraphDB, "
        "so the provisioning outcome is read from the backend's own log.",
    ]
    if args.runs < RUNS:
        limitations.append(f"Shortened run: {args.runs} runs per mode instead of {RUNS}.")
    log.stage("writing_evidence", verdict=verdict)
    write_supporting(
        "single_command_deployment.json",
        observations={"cycles": cycles, "ontology_inputs": inputs},
        metrics={
            **metrics,
            "host": docker_versions(),
            "stack": {
                "project": STACK.project, "name_suffix": STACK.suffix, "api_url": STACK.api_url,
                "ports": STACK.ports,
            },
            "image_ids_per_service": {
                label: sorted({c["images"].get(label, "") for c in cycles}) for label in STACK.services
            },
            "ontology_input_files": len(inputs),
            "registered_configuration": guards["registered_configuration"],
        },
        verdict=verdict, seeds=[], limitations=limitations,
    )
    print(f"Single-command deployment: verdict {verdict}")
    return 1 if verdict == "not_supported" else 0


if __name__ == "__main__":
    raise SystemExit(run_logged(STUDY, main))
