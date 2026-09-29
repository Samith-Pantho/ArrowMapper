#!/usr/bin/env python3
"""
ArrowMapper Single-Command Deployment Test
============================================
NFR4 verification: "The entire system can be deployed with a single command
(`docker-compose up`), starting all services and bringing them to a healthy
state without manual intervention."

Modes (run in a single invocation, hard first then soft — see main(). Soft mode
is skipped if hard mode fails, since there's nothing healthy to restart on top of):
  Hard mode: full teardown-and-rebuild. `docker compose down -v --rmi all
        --remove-orphans` (removes containers, named volumes, and images)
        + `docker compose build --no-cache` (rebuilds from scratch, no
        cached layers) + `docker compose up -d`. Destructive — wipes
        Postgres/GraphDB data volumes. Proves the system stands up cleanly
        with nothing pre-existing.
  Soft mode: restart test. `docker compose down` (stop, keep volumes) +
        `docker compose up -d` (no rebuild, reuses images from hard mode).
        Safe to run repeatedly; proves the one-command bring-up +
        healthcheck behaviour on top of already-built images.

Measures (per mode):
  - wall-clock time from the single "up" command to every container
    reporting "healthy" (or timeout)
  - per-service Docker healthcheck status (`docker inspect`)
  - per-service HTTP/TCP reachability probe against its exposed port
  - container count vs expected count
  - both modes: once the backend reports healthy, polls `docker logs` for
    the backend's own ontology-provisioning log lines (see
    backend/app/infrastructure/graphdb_bootstrap.py's provision_graphdb()) —
    the backend's /health endpoint reports "ok" without ever checking GraphDB,
    so this is the real signal that the single-command deploy also finished
    with the ontology in a usable state, not just that the containers came up.
    Three possible outcomes, read off the log in order:
      - "PCA RDL ontology loaded: ..." appears -> freshly loaded this run
        (expected in hard mode, since it wipes the GraphDB volume).
      - "GraphDB auto-provisioning failed..." (or "...is not reachable")
        appears -> provisioning failed.
      - "ArrowMapper API started successfully." appears with neither of the
        above before it -> the ontology was already loaded from a prior run
        and provision_graphdb() took its skip path (expected in soft mode,
        since it keeps volumes).
    The time from backend-healthy to the matched line is computed from the
    backend container's own log timestamp (exact) against the wall-clock time
    our poll first observed the backend as healthy (accurate to one poll
    interval).

Usage:
    python deployment_test.py

Prereqs: pip install requests
Must be run with docker + docker compose available on PATH. Run from anywhere
in the repo — REPO_ROOT is derived from this file's location (one level up
from Evaluation/), or override with the REPO_ROOT env var.
"""

import json
import os
import socket
import subprocess
import sys
import time
from datetime import datetime

import requests

REPO_ROOT = os.environ.get(
    "REPO_ROOT", os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "NFR4_results")

SERVICES = [
    {"name": "PostgreSQL 15", "container": "arrow_mapper_postgres", "port": 5432, "probe": "tcp"},
    {"name": "GraphDB 10.5.0", "container": "arrow_mapper_graphdb", "port": 7200, "probe": "http",
     "url": "http://localhost:7200/rest/repositories", "expect_status": None},
    {"name": "FastAPI Backend", "container": "arrow_mapper_backend", "port": 8000, "probe": "http",
     "url": "http://localhost:8000/health", "expect_status": 200},
    {"name": "React Frontend", "container": "arrow_mapper_frontend", "port": 5000, "probe": "http",
     "url": "http://localhost:5000", "expect_status": 200},
]

HEALTH_POLL_INTERVAL_S = 5
HEALTH_TIMEOUT_S = 300

BACKEND_CONTAINER = "arrow_mapper_backend"
ONTOLOGY_LOAD_TIMEOUT_S = 120
ONTOLOGY_LOAD_POLL_INTERVAL_S = 3
# Markers from backend/app/infrastructure/graphdb_bootstrap.py (provision_graphdb)
# and backend/app/main.py (lifespan) — see this module's docstring for the
# three-way outcome these are read in order to distinguish.
ONTOLOGY_LOADED_MARKER = "PCA RDL ontology loaded"
ONTOLOGY_ALREADY_LOADED_MARKER = "PCA RDL ontology already loaded"
# "...failed" covers an exception anywhere in provision_graphdb(); the
# "Skipping..." message is the separate non-exception early-return path when
# GraphDB never becomes reachable at all (_wait_for_graphdb_reachable() times
# out) — both must be treated as failures, not conflated with "already_loaded".
ONTOLOGY_FAILED_MARKERS = ["GraphDB auto-provisioning failed", "Skipping GraphDB auto-provisioning"]
BACKEND_STARTUP_COMPLETE_MARKER = "ArrowMapper API started successfully."


def run(cmd):
    print(f"$ {' '.join(cmd)}")
    return subprocess.run(cmd, cwd=REPO_ROOT, check=False, capture_output=True, text=True)


def docker_compose_cmd():
    """Prefer the `docker compose` v2 plugin, fall back to the standalone `docker-compose` binary."""
    probe = subprocess.run(["docker", "compose", "version"], cwd=REPO_ROOT, capture_output=True, text=True)
    if probe.returncode == 0:
        return ["docker", "compose"]
    return ["docker-compose"]


def container_running(container):
    """True if the container currently exists and is in a running state."""
    r = subprocess.run(
        ["docker", "inspect", "--format", "{{.State.Running}}", container],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        return False
    return r.stdout.strip() == "true"


def any_service_running():
    return any(container_running(s["container"]) for s in SERVICES)


def container_health(container):
    """Docker healthcheck status string ('healthy'/'unhealthy'/'starting'), or raw state if no healthcheck."""
    r = subprocess.run(
        ["docker", "inspect", "--format",
         "{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}", container],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        return "not_found"
    return r.stdout.strip()


def tcp_probe(port, timeout=3):
    try:
        with socket.create_connection(("localhost", port), timeout=timeout):
            return True
    except OSError:
        return False


def http_probe(url, expect_status=None, timeout=5):
    try:
        r = requests.get(url, timeout=timeout)
        if expect_status is None:
            return True, r.status_code
        return r.status_code == expect_status, r.status_code
    except requests.RequestException:
        return False, None


def get_container_logs(container):
    r = subprocess.run(["docker", "logs", container], capture_output=True, text=True)
    return (r.stdout or "") + (r.stderr or "")


def _parse_log_line(line):
    """Backend logs one JSON object per line (see app/infrastructure/logging.py).
    Falls back to the raw line if a line isn't valid JSON for any reason."""
    line = line.strip()
    try:
        entry = json.loads(line)
        return {"timestamp": entry.get("timestamp"), "message": entry.get("message"), "raw": line}
    except (json.JSONDecodeError, ValueError):
        return {"timestamp": None, "message": line, "raw": line}


def wait_for_ontology_provisioning(container, timeout_s=ONTOLOGY_LOAD_TIMEOUT_S):
    """Poll `docker logs` for the backend's own PCA RDL ontology auto-provisioning
    outcome (see this module's docstring for the three-way "loaded_fresh" /
    "failed" / "already_loaded" precedence). Markers are searched in log order
    so an already-loaded skip is never mistaken for a failure or vice versa."""
    start = time.time()
    while time.time() - start < timeout_s:
        lines = get_container_logs(container).splitlines()

        loaded_idx = next((i for i, l in enumerate(lines) if ONTOLOGY_LOADED_MARKER in l), None)
        failed_idx = next((i for i, l in enumerate(lines) if any(m in l for m in ONTOLOGY_FAILED_MARKERS)), None)
        already_idx = next((i for i, l in enumerate(lines) if ONTOLOGY_ALREADY_LOADED_MARKER in l), None)
        started_idx = next((i for i, l in enumerate(lines) if BACKEND_STARTUP_COMPLETE_MARKER in l), None)

        if loaded_idx is not None:
            event = _parse_log_line(lines[loaded_idx])
            return {"outcome": "loaded_fresh", "poll_elapsed_s": round(time.time() - start, 1), **event}
        if failed_idx is not None:
            event = _parse_log_line(lines[failed_idx])
            return {"outcome": "failed", "poll_elapsed_s": round(time.time() - start, 1), **event}
        if started_idx is not None:
            # Startup finished without ever logging a fresh load or a failure —
            # provision_graphdb() took its "already loaded, skip" path. Prefer
            # the explicit skip-message line as evidence when present, else
            # fall back to the startup-complete line itself.
            event = _parse_log_line(lines[already_idx if already_idx is not None else started_idx])
            return {"outcome": "already_loaded", "poll_elapsed_s": round(time.time() - start, 1), **event}

        time.sleep(ONTOLOGY_LOAD_POLL_INTERVAL_S)

    return {"outcome": "timeout", "poll_elapsed_s": round(time.time() - start, 1),
            "timestamp": None, "message": None, "raw": None}


def wait_for_all_healthy(timeout_s=HEALTH_TIMEOUT_S):
    start = time.time()
    history = []
    first_healthy = {}
    while time.time() - start < timeout_s:
        statuses = {s["container"]: container_health(s["container"]) for s in SERVICES}
        elapsed = round(time.time() - start, 1)
        now_iso = datetime.now().isoformat(timespec="seconds")
        for container, status in statuses.items():
            if status == "healthy" and container not in first_healthy:
                first_healthy[container] = {"elapsed_s": elapsed, "at": now_iso}
        history.append({"elapsed_s": elapsed, "statuses": dict(statuses)})
        print(f"  [{elapsed:>6.1f}s] " + " | ".join(f"{k}={v}" for k, v in statuses.items()))
        if all(v == "healthy" for v in statuses.values()):
            return True, elapsed, history, first_healthy
        if any(v == "not_found" for v in statuses.values()):
            time.sleep(HEALTH_POLL_INTERVAL_S)
            continue
        time.sleep(HEALTH_POLL_INTERVAL_S)
    return False, round(time.time() - start, 1), history, first_healthy


def teardown_soft(compose_cmd, steps_log):
    """Soft mode: only stop if something's already running; volumes/images kept."""
    print("\nChecking whether related containers are already up...")
    if any_service_running():
        print("Containers detected running — stopping them first (docker compose down, volumes kept)...")
        down_cmd = compose_cmd + ["down"]
        r = run(down_cmd)
        steps_log.append({"step": " ".join(down_cmd), "returncode": r.returncode})
    else:
        print("No related containers currently running — skipping down step.")


def teardown_hard(compose_cmd, steps_log):
    """Hard mode: unconditionally remove containers, named volumes, and images,
    then rebuild every buildable service from scratch (no cache) before starting up."""
    print("\nHard mode: removing all containers, volumes, and images...")
    down_cmd = compose_cmd + ["down", "-v", "--rmi", "all", "--remove-orphans"]
    r_down = run(down_cmd)
    steps_log.append({"step": " ".join(down_cmd), "returncode": r_down.returncode})
    if r_down.returncode != 0:
        print("docker compose down failed:")
        print(r_down.stderr[-2000:])

    build_cmd = compose_cmd + ["build", "--no-cache"]
    print(f"\nRebuilding images from scratch: {' '.join(build_cmd)}")
    r_build = run(build_cmd)
    steps_log.append({"step": " ".join(build_cmd), "returncode": r_build.returncode})
    if r_build.returncode != 0:
        print("docker compose build failed:")
        print(r_build.stderr[-2000:])


def run_deployment_test(mode, compose_cmd):
    """Run one full deployment test (teardown appropriate to `mode`, single-command
    up, wait-for-healthy, per-service probes) and return its result dict."""
    mode_start_dt = datetime.now()
    print("=" * 70)
    print(f"ArrowMapper Single-Command Deployment Benchmark (NFR4) — mode: {mode}")
    print(f"Started at: {mode_start_dt.isoformat(timespec='seconds')}")
    print("=" * 70)

    steps_log = []

    teardown_start = time.time()
    if mode == "hard":
        teardown_hard(compose_cmd, steps_log)
    else:
        teardown_soft(compose_cmd, steps_log)
    teardown_duration_s = round(time.time() - teardown_start, 1)

    up_cmd = compose_cmd + ["up", "-d"]

    print(f"\n Single-command deploy: {' '.join(up_cmd)}")
    deploy_start = time.time()
    r_up = run(up_cmd)
    deploy_issue_time = round(time.time() - deploy_start, 1)
    steps_log.append({"step": " ".join(up_cmd), "returncode": r_up.returncode, "issue_time_s": deploy_issue_time})
    if r_up.returncode != 0:
        print("docker-compose up failed:")
        print(r_up.stderr[-2000:])

    print("\nWaiting for all containers to become healthy...")
    all_healthy, time_to_healthy_s, health_history, first_healthy = wait_for_all_healthy()

    backend_healthy = first_healthy.get(BACKEND_CONTAINER)
    if backend_healthy:
        print(f"\nBackend healthy at {backend_healthy['at']} — checking PCA RDL ontology "
              f"auto-provisioning outcome in its logs...")
        ontology_result = wait_for_ontology_provisioning(BACKEND_CONTAINER)
        # Duration is the host's own wall-clock elapsed time polling for the outcome
        # (poll_elapsed_s, from time.time() — same clock backend_healthy_at was
        # captured with), NOT a diff against the backend container's self-reported
        # log timestamp: the container's clock can be a different timezone (or just
        # drifted) from the host running this script, which previously produced
        # nonsensical negative durations (e.g. exactly -3h off, a tz mismatch).
        duration_from_backend_healthy_s = ontology_result["poll_elapsed_s"] if ontology_result["outcome"] != "skipped" else None
        ontology_result["backend_healthy_at"] = backend_healthy["at"]
        ontology_result["duration_from_backend_healthy_s"] = duration_from_backend_healthy_s
        print(f"  Ontology provisioning outcome: {ontology_result['outcome'].upper()}"
              + (f" ({duration_from_backend_healthy_s}s after backend healthy)"
                 if duration_from_backend_healthy_s is not None else "")
              + (f" — {ontology_result['message']}" if ontology_result.get("message") else ""))
    else:
        print("\nBackend never reported healthy — skipping PCA RDL ontology provisioning check.")
        ontology_result = {
            "outcome": "skipped", "backend_healthy_at": None,
            "duration_from_backend_healthy_s": None, "timestamp": None, "message": None, "raw": None,
        }

    print("\nRunning per-service verification probes...")
    service_results = []
    for s in SERVICES:
        health_status = container_health(s["container"])
        if s["probe"] == "tcp":
            reachable = tcp_probe(s["port"])
            probe_detail = f"tcp:{s['port']} reachable={reachable}"
            passed = reachable and health_status == "healthy"
        else:
            ok, status_code = http_probe(s["url"], s.get("expect_status"))
            probe_detail = f"GET {s['url']} -> {status_code}"
            passed = ok and health_status == "healthy"
        print(f"  {s['name']:<20} container={health_status:<10} {probe_detail} -> {'PASS' if passed else 'FAIL'}")
        service_results.append({
            "name": s["name"],
            "container": s["container"],
            "port": s["port"],
            "docker_health_status": health_status,
            "probe": probe_detail,
            "pass": passed,
        })

    total = len(service_results)
    passed = sum(1 for s in service_results if s["pass"])

    mode_end_dt = datetime.now()
    total_duration_s = round((mode_end_dt - mode_start_dt).total_seconds(), 1)

    ontology_pass = ontology_result["outcome"] in ("loaded_fresh", "already_loaded")

    summary = {
        "mode": mode,
        "started_at": mode_start_dt.isoformat(timespec="seconds"),
        "finished_at": mode_end_dt.isoformat(timespec="seconds"),
        "teardown_duration_s": teardown_duration_s,
        "single_deploy_command": " ".join(up_cmd),
        "all_containers_healthy": all_healthy,
        "time_to_healthy_s": time_to_healthy_s,
        "deploy_command_issue_time_s": deploy_issue_time,
        "backend_healthy_at": ontology_result["backend_healthy_at"],
        "ontology_provisioning_outcome": ontology_result["outcome"],
        "ontology_provisioning_at": ontology_result.get("timestamp"),
        "ontology_provisioning_duration_from_backend_healthy_s": ontology_result["duration_from_backend_healthy_s"],
        "ontology_provisioning_log_line": ontology_result.get("message"),
        "total_duration_s": total_duration_s,
        "services_passed": passed,
        "services_total": total,
        "overall_pass": all_healthy and passed == total and ontology_pass,
    }

    print(f"\n[{mode}] {passed}/{total} services healthy & reachable | time to healthy: {time_to_healthy_s}s "
          f"| ontology: {ontology_result['outcome']} | total mode duration: {total_duration_s}s "
          f"| finished at: {summary['finished_at']} | NFR4: {'PASS' if summary['overall_pass'] else 'FAIL'}")

    return {
        "summary": summary,
        "steps": steps_log,
        "services": service_results,
        "health_poll_history": health_history,
        "ontology_provisioning": ontology_result,
    }


def generate_markdown_report(results_by_mode, path):
    lines = [
        "# NFR4: Single-Command Deployment — Results",
        "",
        "Both modes below were run in this order within a single invocation: "
        "**hard** (full teardown + rebuild-from-scratch) first, then **soft** "
        "(restart on top of the images the hard run just built).",
    ]
    for mode, result in results_by_mode.items():
        summary = result["summary"]
        lines += [
            "",
            f"## {mode.capitalize()} mode",
            "",
            f"**Started at:** {summary['started_at']} | **Finished at:** {summary['finished_at']}",
            f"**Deploy command:** `{summary['single_deploy_command']}`",
            "",
            f"**Result:** {summary['services_passed']}/{summary['services_total']} services healthy — "
            f"{'PASS' if summary['overall_pass'] else 'FAIL'}",
            f"**Teardown/rebuild duration:** {summary['teardown_duration_s']}s",
            f"**Time to all-healthy:** {summary['time_to_healthy_s']}s"
            + ("" if summary["all_containers_healthy"] else " (timed out before all containers reported healthy)"),
            f"**Total mode duration:** {summary['total_duration_s']}s",
            "",
            "| Service | Container | Port | Docker Health | Probe | Status |",
            "|---------|-----------|------|----------------|-------|--------|",
        ]
        for s in result["services"]:
            status = "PASS" if s["pass"] else "**FAIL**"
            lines.append(
                f"| {s['name']} | {s['container']} | {s['port']} | {s['docker_health_status']} "
                f"| {s['probe']} | {status} |"
            )

        outcome = summary["ontology_provisioning_outcome"]
        outcome_label = {
            "loaded_fresh": "Loaded fresh (expected in hard mode — volume was wiped)",
            "already_loaded": "Already loaded, skipped (expected in soft mode — volume kept)",
            "failed": "**FAILED**",
            "timeout": f"**TIMEOUT** (no outcome within {ONTOLOGY_LOAD_TIMEOUT_S}s)",
            "skipped": "Skipped — backend never reported healthy",
        }.get(outcome, outcome)
        duration = summary["ontology_provisioning_duration_from_backend_healthy_s"]
        lines += [
            "",
            "**PCA RDL ontology auto-provisioning** (backend/app/infrastructure/graphdb_bootstrap.py):",
            "",
            f"- Backend healthy at (host clock): {summary['backend_healthy_at'] or '—'}",
            f"- Outcome: {outcome_label}",
            f"- Outcome logged at (backend container's own clock — informational only, "
            f"not used for the duration below since it may not share the host's clock/timezone): "
            f"{summary['ontology_provisioning_at'] or '—'}",
            f"- Time from backend-healthy to outcome (host clock, both ends): "
            f"{f'{duration}s' if duration is not None else '—'}",
            f"- Log line: `{summary['ontology_provisioning_log_line']}`" if summary["ontology_provisioning_log_line"] else "- Log line: —",
        ]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Markdown report saved to {path}")


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    compose_cmd = docker_compose_cmd()

    # Hard mode first (full teardown + rebuild from scratch). Soft mode only
    # runs if hard mode passed — restarting "on top of" images/volumes from a
    # hard-mode run that never came up clean would just measure a broken stack.
    results_by_mode = {"hard": run_deployment_test("hard", compose_cmd)}

    if results_by_mode["hard"]["summary"]["overall_pass"]:
        results_by_mode["soft"] = run_deployment_test("soft", compose_cmd)
    else:
        print("\nHard mode failed — skipping soft mode (nothing healthy to restart on top of).")

    overall_pass = all(r["summary"]["overall_pass"] for r in results_by_mode.values())
    print(f"\n{'=' * 70}\nOverall NFR4 (hard{' + soft' if 'soft' in results_by_mode else ', soft skipped'}): "
          f"{'PASS' if overall_pass else 'FAIL'}\n{'=' * 70}")

    result = {
        "overall_pass": overall_pass,
        "modes": results_by_mode,
    }

    json_path = os.path.join(OUTPUT_DIR, "NFR4_Deployment_Results.json")
    with open(json_path, "w") as f:
        json.dump(result, f, indent=2)
    print(f"Results saved to {json_path}")

    generate_markdown_report(results_by_mode, path=os.path.join(OUTPUT_DIR, "NFR4_Deployment_Results.md"))

    sys.exit(0 if overall_pass else 1)


if __name__ == "__main__":
    main()
