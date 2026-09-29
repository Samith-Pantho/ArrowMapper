#!/usr/bin/env bash
# Runs every evaluation in this project, one after another (never in
# parallel), printing a clear banner before each one so it's obvious what's
# currently running. Continues past individual failures — these are
# independent evaluations, not a CI gate — and prints a pass/fail summary of
# every step at the end. Each step's full output is also teed to its own log
# file under Evaluation/run_all_logs/<run-timestamp>/, in case you want to
# scroll back through a specific step without hunting through terminal
# scrollback.
#
# Usage:
#   ./run_all_evaluations.sh
#
# Order:
#   1. Backend test suite + coverage   (run_backend_tests.sh)
#   2. Frontend test suite + coverage  (run_frontend_tests.sh)
#   3. NFR1, NFR2, NFR3, NFR5, NFR6, NFR7, in order (NFR4 moved to last — see 5).
#   4. Every other standalone Evaluation script, alphabetically. Excludes
#      deployment_test.py (see 5), db_test_cleanup.py (a shared library with
#      no standalone behavior — nothing to run), and junit_to_json.py (an
#      internal helper that takes specific CLI file arguments; it's already
#      invoked automatically by run_backend_tests.sh in step 1).
#   5. NFR4: Single-Command Deployment (deployment_test.py) — last, and only
#      if every step above passed. It tears down and rebuilds the whole
#      Docker stack, which every other step here depends on staying up, so it
#      can only safely run once nothing else needs that stack anymore; if
#      anything above failed, it's skipped rather than risk deployment-testing
#      a build that already has known-broken pieces. It runs hard mode (full
#      teardown + rebuild from scratch) first, and only runs soft mode
#      (restart on top of what hard mode built) if hard mode itself passed.
#
# Prereqs:
#   - backend/app/tests/.venvTest and frontend-react/node_modules already set up
#     (see run_backend_tests.sh / run_frontend_tests.sh for details).
#   - Evaluation/.venv with: playwright, requests, tabulate, matplotlib,
#     psycopg2-binary, rdflib — plus `playwright install chromium` for the two
#     browser-driven scripts (guided_mapping_evaluation.py, responsive_test.py).
#   - The full stack (docker compose up -d) already running, since every
#     script below except the backend/frontend suites hits the live API.

set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_PYTHON="$SCRIPT_DIR/.venv/bin/python3"
RUN_ID="$(date +%Y%m%d_%H%M%S)"
LOG_DIR="$SCRIPT_DIR/run_all_logs/$RUN_ID"

if [ ! -x "$VENV_PYTHON" ]; then
  echo "Evaluation/.venv not found at $VENV_PYTHON" >&2
  echo "Create it first, e.g.:" >&2
  echo "  python3 -m venv $SCRIPT_DIR/.venv" >&2
  echo "  $VENV_PYTHON -m pip install playwright requests tabulate matplotlib psycopg2-binary rdflib" >&2
  echo "  $VENV_PYTHON -m playwright install chromium" >&2
  exit 1
fi

mkdir -p "$LOG_DIR"

STEP_NAMES=()
STEP_STATUSES=()
RUN_STARTED="$(date +%s)"

run_step() {
  local label="$1"
  local slug="$2"
  shift 2
  local log_file="$LOG_DIR/$slug.log"

  echo
  echo "======================================================================"
  echo "NOW RUNNING: $label"
  echo "(log: $log_file)"
  echo "======================================================================"

  "$@" 2>&1 | tee "$log_file"
  local status=${PIPESTATUS[0]}

  STEP_NAMES+=("$label")
  if [ "$status" -eq 0 ]; then
    STEP_STATUSES+=("PASS")
    echo "----- $label: done -----"
  else
    STEP_STATUSES+=("FAIL (exit $status)")
    echo "----- $label: FAILED (exit $status) -----"
  fi
}

run_py_step() {
  local label="$1"
  local slug="$2"
  local script="$3"
  run_step "$label" "$slug" bash -c "cd '$SCRIPT_DIR' && '$VENV_PYTHON' '$script'"
}

any_step_failed() {
  for status in "${STEP_STATUSES[@]}"; do
    [[ "$status" == FAIL* ]] && return 0
  done
  return 1
}

# ── 1. Backend suite ─────────────────────────────────────────────────
run_step "Backend test suite (run_backend_tests.sh)" "01_backend_suite" \
  bash "$SCRIPT_DIR/run_backend_tests.sh"

# ── 2. Frontend suite ────────────────────────────────────────────────
run_step "Frontend test suite (run_frontend_tests.sh)" "02_frontend_suite" \
  bash "$SCRIPT_DIR/run_frontend_tests.sh"

# ── 3. NFR1, NFR2, NFR3, NFR5, NFR6, NFR7 (NFR4 moved to step 5, last) ──
run_py_step "NFR1: Structured JSON Logging"     "03_nfr1_logging"      "logging_evaluation_test.py"
run_py_step "NFR2: API Concurrency Benchmark"   "04_nfr2_concurrency"  "concurrent_users_test.py"
run_py_step "NFR3: Company Data Isolation"      "05_nfr3_isolation"    "company_isolation_test.py"
run_py_step "NFR5: Responsive Design"           "06_nfr5_responsive"   "responsive_test.py"
run_py_step "NFR6: OpenAPI Specification"       "07_nfr6_openapi"      "openapi_test.py"
run_py_step "NFR7: Test Coverage Evaluation"    "08_nfr7_coverage"     "coverage_evaluation_test.py"

# ── 4. Everything else ───────────────────────────────────────────────
OTHER_SCRIPTS=(
  comparison_evaluation.py
  guided_mapping_evaluation.py
  module_coverage_test.py
  ontology_verification_suite.py
  persistence_evaluation.py
  security_evaluation_test.py
  validation_evaluation.py
)
n=9
for script in "${OTHER_SCRIPTS[@]}"; do
  slug="$(printf '%02d' "$n")_$(basename "$script" .py)"
  run_py_step "$script" "$slug" "$script"
  n=$((n + 1))
done

# ── 5. NFR4: Single-Command Deployment — last, only if everything above passed ──
if any_step_failed; then
  echo
  echo "======================================================================"
  echo "SKIPPING NFR4: Single-Command Deployment (deployment_test.py)"
  echo "One or more earlier steps failed — skipping, since this step tears"
  echo "down and rebuilds the whole Docker stack and there's no point"
  echo "deployment-testing a build that already has known-broken pieces."
  echo "======================================================================"
  STEP_NAMES+=("NFR4: Single-Command Deployment")
  STEP_STATUSES+=("SKIPPED")
else
  run_py_step "NFR4: Single-Command Deployment (hard mode, then soft mode if hard passes)" \
    "16_nfr4_deployment" "deployment_test.py"
fi

# ── Summary ──────────────────────────────────────────────────────────
RUN_ENDED="$(date +%s)"
ELAPSED=$((RUN_ENDED - RUN_STARTED))

echo
echo "======================================================================"
echo "SUMMARY  (total time: $((ELAPSED / 60))m $((ELAPSED % 60))s)"
echo "======================================================================"
for i in "${!STEP_NAMES[@]}"; do
  printf "%-45s %s\n" "${STEP_NAMES[$i]}" "${STEP_STATUSES[$i]}"
done
echo
echo "Per-step logs saved under $LOG_DIR"

for status in "${STEP_STATUSES[@]}"; do
  if [[ "$status" == FAIL* ]]; then
    exit 1
  fi
done
exit 0
