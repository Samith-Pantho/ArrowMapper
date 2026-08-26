#!/usr/bin/env python3
"""
ArrowMapper Evaluation Suite — Run All
=========================================
Runs every automated evaluation script in this folder, one by one, against
the live running system. Does not modify any of the individual scripts —
it just invokes each as a subprocess, streams its output live, tees it to
a per-script log file, and prints a pass/fail-style summary at the end.

Order matters: the backend/frontend test suites run first (they don't touch
the live Docker stack, and prove code correctness before anything else).
NFR4 (deployment) runs next since it restarts the whole stack — everything
after it needs the stack up and healthy.

Usage:
    python run_all_tests.py [python_bin]

    python_bin defaults to the PYTHON_BIN env var, or sys.executable if unset.
    Used only for the .py scripts — the .sh scripts always run via bash.

Prereqs: each script has its own prereqs (see its docstring). In particular:
  - responsive_test.py needs playwright (+ `playwright install chromium`)
  - ontology_verification_suite.py needs rdflib and a populated GraphDB
  - security_evaluation_test.py needs psycopg2-binary (direct read-only Postgres check)
  - logging_evaluation_test.py needs `docker` on PATH (tails the backend container's logs)
  - run_backend_tests.sh needs backend/app/tests/.venvTest set up
  - run_frontend_tests.sh needs frontend-react/node_modules installed
  - coverage_evaluation_test.py and module_coverage_test.py just parse the
    coverage/test-result JSON files written by the two suites above
    (Evaluation/Test_coverage/) and need matplotlib
"""

import os
import subprocess
import sys
from datetime import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

TESTS = [
    ("Backend Test Suite", "run_backend_tests.sh", "bash"),
    ("Frontend Test Suite", "run_frontend_tests.sh", "bash"),
    ("NFR7 Test Coverage", "coverage_evaluation_test.py", "python"),
    ("Test Suite Results — Per-Module Coverage", "module_coverage_test.py", "python"),
    ("NFR4 Single-Command Deployment", "deployment_test.py", "python"),
    ("NFR1 API Response Time", "performance_test.py", "python"),
    ("NFR2 Concurrency (30 users)", "concurrent_users_test.py", "python"),
    ("NFR3 Company Data Isolation", "company_isolation_test.py", "python"),
    ("Security Evaluation", "security_evaluation_test.py", "python"),
    ("NFR5 Responsive Design", "responsive_test.py", "python"),
    ("NFR6 OpenAPI Specification", "openapi_test.py", "python"),
    ("Ontology Verification Suite", "ontology_verification_suite.py", "python"),
    ("Validation Pipeline Evaluation", "validation_evaluation.py", "python"),
    ("Persistence & Version-History Evaluation (Claim 2)", "persistence_evaluation.py", "python"),
    ("Cross-Company Comparison Evaluation (Claim 4)", "comparison_evaluation.py", "python"),
    ("NFR8 Structured JSON Logging", "logging_evaluation_test.py", "python"),
]


def run_one(python_bin, script, kind, log_path):
    """Run one script as a subprocess, streaming output live and teeing it to log_path.
    Returns the process exit code."""
    command = [python_bin, script] if kind == "python" else ["bash", script]
    with open(log_path, "w", encoding="utf-8") as log_file:
        process = subprocess.Popen(
            command,
            cwd=SCRIPT_DIR,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        for line in process.stdout:
            print(line, end="")
            log_file.write(line)
        process.wait()
        return process.returncode


def main():
    python_bin = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("PYTHON_BIN", sys.executable)

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_dir = os.path.join(SCRIPT_DIR, "run_logs", run_id)
    os.makedirs(log_dir, exist_ok=True)

    print("=" * 70)
    print(f"ArrowMapper Evaluation Suite — running {len(TESTS)} scripts")
    print(f"Python: {python_bin}")
    print(f"Logs:   {log_dir}")
    print("=" * 70)

    results = []
    for name, script, kind in TESTS:
        script_path = os.path.join(SCRIPT_DIR, script)
        log_path = os.path.join(log_dir, os.path.splitext(script)[0] + ".log")

        print(f"\n{'-' * 70}")
        print(f">>> {name}  ({script})")
        print(f"{'-' * 70}")

        if not os.path.exists(script_path):
            print(f"  SKIPPED — file not found: {script_path}")
            results.append((name, script, "SKIPPED", None, log_path))
            continue

        exit_code = run_one(python_bin, script, kind, log_path)
        status = "COMPLETED" if exit_code == 0 else f"CRASHED (exit {exit_code})"
        results.append((name, script, status, exit_code, log_path))

    print(f"\n{'=' * 70}")
    print("SUMMARY")
    print(f"{'=' * 70}")
    for name, script, status, exit_code, log_path in results:
        print(f"{status:<20} {name:<38} log: {os.path.relpath(log_path, SCRIPT_DIR)}")

    crashed = [r for r in results if r[3] not in (0, None)]
    print()
    if not crashed:
        print(f"All {len(TESTS)} scripts ran to completion without crashing.")
        print("Note: a script completing does not by itself mean every check inside it")
        print("passed — check each script's own PASS/FAIL output and results folder.")
    else:
        print(f"{len(crashed)}/{len(TESTS)} script(s) crashed — see logs above for details.")

    sys.exit(1 if crashed else 0)


if __name__ == "__main__":
    main()
