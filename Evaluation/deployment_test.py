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


def wait_for_all_healthy(timeout_s=HEALTH_TIMEOUT_S):
    start = time.time()
    history = []
    while time.time() - start < timeout_s:
        statuses = {s["container"]: container_health(s["container"]) for s in SERVICES}
        elapsed = round(time.time() - start, 1)
        history.append({"elapsed_s": elapsed, "statuses": dict(statuses)})
        print(f"  [{elapsed:>6.1f}s] " + " | ".join(f"{k}={v}" for k, v in statuses.items()))
        if all(v == "healthy" for v in statuses.values()):
            return True, elapsed, history
        if any(v == "not_found" for v in statuses.values()):
            time.sleep(HEALTH_POLL_INTERVAL_S)
            continue
        time.sleep(HEALTH_POLL_INTERVAL_S)
    return False, round(time.time() - start, 1), history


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
    all_healthy, time_to_healthy_s, health_history = wait_for_all_healthy()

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

    summary = {
        "mode": mode,
        "started_at": mode_start_dt.isoformat(timespec="seconds"),
        "finished_at": mode_end_dt.isoformat(timespec="seconds"),
        "teardown_duration_s": teardown_duration_s,
        "single_deploy_command": " ".join(up_cmd),
        "all_containers_healthy": all_healthy,
        "time_to_healthy_s": time_to_healthy_s,
        "deploy_command_issue_time_s": deploy_issue_time,
        "total_duration_s": total_duration_s,
        "services_passed": passed,
        "services_total": total,
        "overall_pass": all_healthy and passed == total,
    }

    print(f"\n[{mode}] {passed}/{total} services healthy & reachable | time to healthy: {time_to_healthy_s}s "
          f"| total mode duration: {total_duration_s}s | finished at: {summary['finished_at']} "
          f"| NFR4: {'PASS' if summary['overall_pass'] else 'FAIL'}")

    return {
        "summary": summary,
        "steps": steps_log,
        "services": service_results,
        "health_poll_history": health_history,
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
