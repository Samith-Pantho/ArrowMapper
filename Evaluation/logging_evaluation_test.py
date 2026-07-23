#!/usr/bin/env python3
"""
ArrowMapper Structured JSON Logging Evaluation (NFR8)
=========================================================
Verifies NFR8: "The system produces structured JSON logs, and every
significant user action is captured in a queryable audit trail."
(Results_and_Evaluation_Planning.md §7.6.8 / §12.)

Two evidence channels:
  A. System logs — tails a larger window of the live backend container's
     stdout/stderr (raw output is dominated by uvicorn's plain-text
     access-log lines, e.g. the healthcheck's periodic GET /health),
     filters for the application's own structured log lines (those
     starting with `{"timestamp"`), and saves the most recent ones to
     docker_log_sample.txt. Validates they're well-formed JSON with the fields
     `JSONFormatter` emits (timestamp, level, logger, message, module,
     function, line) — see backend/app/infrastructure/logging.py.
  B. Audit log — calls GET /api/v1/audit/?limit=10 and saves the raw
     response to audit_log_sample.json, validating each row has the
     fields the audit endpoint guarantees.

Usage:
    python logging_evaluation_test.py

Prereqs: pip install requests
Requires `docker` on PATH and the arrow_mapper_backend container running.
"""

import json
import os
import subprocess

import requests
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BASE_URL = "http://localhost:8000"
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "NFR8_results")

# Greyscale only — Method A (dark grey) vs. Method B (medium grey), each
# also direct-labeled beside its row, so no separate legend is needed.
COLOR_METHOD_A = "#2b2b29"
COLOR_METHOD_B = "#7a7973"
COLOR_INK = "#0b0b0b"
COLOR_MUTED = "#52514e"

ADMIN_EMAIL = "admin@admin.com"
ADMIN_PASSWORD = "admin"

BACKEND_CONTAINER = "arrow_mapper_backend"
LOG_SEARCH_WINDOW = 1000   # raw lines to pull from `docker logs` and search within
LOG_SAMPLE_SIZE = 30       # most recent structured JSON lines to keep in docker_log_sample.txt
AUDIT_LOG_LIMIT = 10

REQUIRED_LOG_FIELDS = ["timestamp", "level", "logger", "message", "module", "function", "line"]
REQUIRED_AUDIT_FIELDS = ["audit_log_id", "timestamp", "user_id", "user_name", "actionType", "logType", "message", "ipAddress"]


def _draw_box(ax, x, y, w, h, text, color, fontsize=10):
    """Rounded box with centered text; returns (left-center, right-center) anchor points for arrows."""
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        linewidth=2, edgecolor=color, facecolor="#fcfcfb", zorder=2,
    )
    ax.add_patch(box)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fontsize, color=COLOR_INK, zorder=3)
    return (x, y + h / 2), (x + w, y + h / 2)


def _draw_arrow(ax, start, end, color):
    ax.annotate("", xy=end, xytext=start,
                arrowprops=dict(arrowstyle="-|>", color=color, lw=2, shrinkA=2, shrinkB=2), zorder=1)


def generate_architecture_diagram(path):
    """Static reference diagram (no live data needed) showing the two structured
    JSON logging channels this script verifies, so the "two channels" story is
    clear before the sample text/JSON evidence below it:
      Method A: logger.info() -> JSONFormatter -> stdout + logs/app.log + logs/error.log
                (backend/app/infrastructure/logging.py)
      Method B: log_audit() -> audit_log table -> GET /api/v1/audit
                (backend/app/services/audit_service.py, app/api/routes/audit.py)
    """
    fig, ax = plt.subplots(figsize=(11, 5))

    # ── Method A (top row) ──
    ax.text(0.1, 4.55, "Method A — operational logs", fontsize=12, fontweight="bold", color=COLOR_METHOD_A)
    ax.text(0.1, 4.2, "every logger.info()/warning()/error() call — for operators", fontsize=9, color=COLOR_MUTED)

    _, a1_r = _draw_box(ax, 0.1, 3.0, 2.0, 0.9, "logger.info()\n(application code)", COLOR_METHOD_A)
    a2_l, a2_r = _draw_box(ax, 2.9, 3.0, 2.2, 0.9, "JSONFormatter\n(infrastructure/\nlogging.py)", COLOR_METHOD_A, fontsize=9)
    _draw_arrow(ax, a1_r, a2_l, COLOR_METHOD_A)

    sink_specs = [
        ("stdout\n(docker logs)", 3.85),
        ("logs/app.log\n(rotating, all levels)", 3.0),
        ("logs/error.log\n(rotating, ERROR+ only)", 2.15),
    ]
    for label, y in sink_specs:
        b_l, _ = _draw_box(ax, 6.0, y, 2.9, 0.7, label, COLOR_METHOD_A, fontsize=9)
        _draw_arrow(ax, a2_r, b_l, COLOR_METHOD_A)

    # ── Method B (bottom row) ──
    ax.text(0.1, 1.55, "Method B — audit trail", fontsize=12, fontweight="bold", color=COLOR_METHOD_B)
    ax.text(0.1, 1.2, "significant user actions only — for compliance/traceability", fontsize=9, color=COLOR_MUTED)

    _, b1_r = _draw_box(ax, 0.1, 0.0, 2.0, 0.9, "log_audit()\n(audit_service.py)", COLOR_METHOD_B, fontsize=9)
    b2_l, b2_r = _draw_box(ax, 2.9, 0.0, 2.2, 0.9, "audit_log table\n(PostgreSQL)", COLOR_METHOD_B)
    _draw_arrow(ax, b1_r, b2_l, COLOR_METHOD_B)
    b3_l, _ = _draw_box(ax, 6.0, 0.0, 2.9, 0.9, "GET /api/v1/audit\n(api/routes/audit.py)", COLOR_METHOD_B, fontsize=9)
    _draw_arrow(ax, b2_r, b3_l, COLOR_METHOD_B)

    ax.set_xlim(0, 9.1)
    ax.set_ylim(-0.3, 5.0)
    ax.axis("off")
    ax.set_title("NFR8: Two structured JSON logging channels", fontweight="bold", fontsize=13, pad=12)

    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Architecture diagram saved to {path}")


def get_admin_token():
    resp = requests.post(f"{BASE_URL}/api/v1/auth/login", json={
        "email": ADMIN_EMAIL, "password": ADMIN_PASSWORD
    })
    resp.raise_for_status()
    return resp.json()["access_token"]


def capture_docker_logs(container, tail):
    """`docker logs` writes to both stdout and stderr; capture and combine both."""
    result = subprocess.run(
        ["docker", "logs", "--tail", str(tail), container],
        capture_output=True, text=True,
    )
    combined = result.stdout + result.stderr
    return combined, result.returncode


def extract_json_log_lines(raw_text):
    """Split raw `docker logs` output into structured JSON lines (the app's own
    JSONFormatter output, e.g. `{"timestamp": ...}`) vs everything else (mainly
    uvicorn's plain-text access log, like the healthcheck's periodic GET /health)."""
    lines = [line for line in raw_text.splitlines() if line.strip()]
    json_line_strings = []
    json_line_objects = []
    malformed_json_lines = []
    non_json_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("{"):
            try:
                json_line_objects.append(json.loads(stripped))
                json_line_strings.append(stripped)
            except json.JSONDecodeError:
                malformed_json_lines.append(line)
        else:
            non_json_lines.append(line)

    return {
        "total_lines_searched": len(lines),
        "json_line_strings": json_line_strings,
        "json_line_objects": json_line_objects,
        "non_json_lines": len(non_json_lines),
        "malformed_json_lines": len(malformed_json_lines),
    }


def evaluate_log_sample(extracted, sample_size):
    """Evaluate just the most recent `sample_size` structured JSON lines — the ones
    actually written to docker_log_sample.txt."""
    sample_objects = extracted["json_line_objects"][-sample_size:]
    missing_field_lines = [
        data for data in sample_objects if not all(field in data for field in REQUIRED_LOG_FIELDS)
    ]

    return {
        "total_lines_searched": extracted["total_lines_searched"],
        "json_lines_found_in_search_window": len(extracted["json_line_objects"]),
        "non_json_lines_in_search_window": extracted["non_json_lines"],
        "malformed_json_lines_in_search_window": extracted["malformed_json_lines"],
        "json_lines_in_sample": len(sample_objects),
        "sample_lines_missing_required_fields": len(missing_field_lines),
        "sample_json_line": sample_objects[-1] if sample_objects else None,
    }


def evaluate_audit_rows(payload):
    logs = payload.get("logs", []) if isinstance(payload, dict) else []
    rows_missing_fields = [
        row for row in logs if not all(field in row for field in REQUIRED_AUDIT_FIELDS)
    ]
    return {
        "rows_returned": len(logs),
        "rows_missing_required_fields": len(rows_missing_fields),
        "sample_row": logs[0] if logs else None,
    }


def generate_markdown_report(log_eval, audit_eval, checks, path):
    total = len(checks)
    passed = sum(1 for c in checks if c["pass"])
    lines = [
        "# NFR8: Structured JSON Logging — Results",
        "",
        f"**Result: {passed}/{total} checks passed** — "
        f"{'PASS' if passed == total else 'FAIL — see failures below'}",
        "",
        "## Two structured JSON logging channels",
        "",
        "![Two structured JSON logging channels](NFR8_Logging_Architecture.png)",
        "",
        "## Evidence channel A — System logs (`docker_log_sample.txt`)",
        "",
        f"- Raw lines searched: {log_eval['total_lines_searched']}",
        f"- Structured JSON lines found in search window: {log_eval['json_lines_found_in_search_window']}",
        f"- Plain-text lines in search window (e.g. uvicorn access log): {log_eval['non_json_lines_in_search_window']}",
        f"- Malformed JSON lines in search window: {log_eval['malformed_json_lines_in_search_window']}",
        f"- JSON lines kept in the sample file: {log_eval['json_lines_in_sample']}",
        f"- Sample lines missing a required field: {log_eval['sample_lines_missing_required_fields']}",
        "",
        "## Evidence channel B — Audit log (`audit_log_sample.json`)",
        "",
        f"- Rows returned: {audit_eval['rows_returned']}",
        f"- Rows missing a required field: {audit_eval['rows_missing_required_fields']}",
        "",
        "## Checks",
        "",
        "| Check | Result | Evidence |",
        "|-------|--------|----------|",
    ]
    for c in checks:
        result = "PASS" if c["pass"] else "**FAIL**"
        lines.append(f"| {c['name']} | {result} | {c['evidence']} |")

    if passed != total:
        lines += ["", "## Failures", ""]
        for c in checks:
            if not c["pass"]:
                lines.append(f"- **{c['name']}**: {c['evidence']}")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Markdown report saved to {path}")


def main():
    print("=" * 70)
    print("ArrowMapper Structured JSON Logging Evaluation (NFR8)")
    print("=" * 70)

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    diagram_path = os.path.join(OUTPUT_DIR, "NFR8_Logging_Architecture.png")
    generate_architecture_diagram(diagram_path)

    print(f"\n[A] Searching last {LOG_SEARCH_WINDOW} lines of `docker logs {BACKEND_CONTAINER}` "
          f"for structured JSON log lines...")
    raw_logs, docker_returncode = capture_docker_logs(BACKEND_CONTAINER, LOG_SEARCH_WINDOW)
    extracted = extract_json_log_lines(raw_logs)

    sample_lines = extracted["json_line_strings"][-LOG_SAMPLE_SIZE:]
    log_sample_path = os.path.join(OUTPUT_DIR, "docker_log_sample.txt")
    with open(log_sample_path, "w", encoding="utf-8") as f:
        f.write("\n".join(sample_lines) + ("\n" if sample_lines else ""))
    print(f"  Saved {len(sample_lines)} structured JSON line(s) to {log_sample_path}")

    log_eval = evaluate_log_sample(extracted, LOG_SAMPLE_SIZE)
    print(f"  Searched {log_eval['total_lines_searched']} raw lines: "
          f"{log_eval['json_lines_found_in_search_window']} structured JSON, "
          f"{log_eval['non_json_lines_in_search_window']} plain-text (e.g. uvicorn access log), "
          f"{log_eval['malformed_json_lines_in_search_window']} malformed")

    print(f"\n[B] Fetching last {AUDIT_LOG_LIMIT} audit log rows via GET /api/v1/audit/...")
    token = get_admin_token()
    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.get(f"{BASE_URL}/api/v1/audit/", headers=headers, params={"limit": AUDIT_LOG_LIMIT})
    resp.raise_for_status()
    audit_payload = resp.json()
    audit_sample_path = os.path.join(OUTPUT_DIR, "audit_log_sample.json")
    with open(audit_sample_path, "w", encoding="utf-8") as f:
        json.dump(audit_payload, f, indent=2)
    print(f"  Saved to {audit_sample_path}")

    audit_eval = evaluate_audit_rows(audit_payload)
    print(f"  {audit_eval['rows_returned']} row(s) returned | "
          f"{audit_eval['rows_missing_required_fields']} missing required fields")

    checks = [
        {
            "name": "docker logs captured successfully",
            "pass": docker_returncode == 0 and log_eval["total_lines_searched"] > 0,
            "evidence": f"docker exit code {docker_returncode}; "
                        f"{log_eval['total_lines_searched']} raw line(s) searched",
        },
        {
            "name": "backend emits structured JSON application logs",
            "pass": log_eval["json_lines_found_in_search_window"] > 0,
            "evidence": f"{log_eval['json_lines_found_in_search_window']} JSON line(s) found "
                        f"in the last {LOG_SEARCH_WINDOW} raw lines",
        },
        {
            "name": "structured log lines contain all required JSONFormatter fields",
            "pass": log_eval["json_lines_in_sample"] > 0 and log_eval["sample_lines_missing_required_fields"] == 0,
            "evidence": f"{log_eval['sample_lines_missing_required_fields']}/{log_eval['json_lines_in_sample']} "
                        f"sampled JSON line(s) missing a required field",
        },
        {
            "name": "audit log API returns rows",
            "pass": audit_eval["rows_returned"] > 0,
            "evidence": f"{audit_eval['rows_returned']} row(s) returned",
        },
        {
            "name": "audit log rows contain all required fields",
            "pass": audit_eval["rows_returned"] > 0 and audit_eval["rows_missing_required_fields"] == 0,
            "evidence": f"{audit_eval['rows_missing_required_fields']}/{audit_eval['rows_returned']} "
                        f"row(s) missing a required field",
        },
    ]

    total = len(checks)
    passed = sum(1 for c in checks if c["pass"])
    print(f"\n{passed}/{total} checks passed | NFR8: {'PASS' if passed == total else 'FAIL'}")
    if passed != total:
        print("Failures:")
        for c in checks:
            if not c["pass"]:
                print(f"  - {c['name']}: {c['evidence']}")

    result = {
        "log_evidence_file": "docker_log_sample.txt",
        "audit_evidence_file": "audit_log_sample.json",
        "log_evaluation": log_eval,
        "audit_evaluation": audit_eval,
        "checks": checks,
        "summary": {
            "total_checks": total, "passed": passed, "failed": total - passed,
            "overall_pass": passed == total,
        },
    }
    json_path = os.path.join(OUTPUT_DIR, "NFR8_Logging_Results.json")
    with open(json_path, "w") as f:
        json.dump(result, f, indent=2)
    print(f"\nResults saved to {json_path}")

    generate_markdown_report(log_eval, audit_eval, checks, path=os.path.join(OUTPUT_DIR, "NFR8_Logging_Results.md"))


if __name__ == "__main__":
    main()
