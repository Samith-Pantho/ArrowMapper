#!/usr/bin/env bash
# Runs the full backend pytest suite (with coverage) and writes the complete,
# unabridged output plus machine-readable coverage/test-result JSON files to
# Evaluation/Test_coverage/.
#
# Usage:
#   ./run_backend_tests.sh
#
# Prereqs: backend/app/tests/.venvTest/bin/python must exist with
# pytest, pytest-cov, pytest-asyncio, respx installed.
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "$SCRIPT_DIR")"
BACKEND_DIR="$REPO_ROOT/backend"
PYTHON_BIN="$BACKEND_DIR/app/tests/.venvTest/bin/python"
OUT_DIR="$SCRIPT_DIR/Test_coverage"
OUTPUT_FILE="$OUT_DIR/backend_test_results.md"
COVERAGE_JSON="$OUT_DIR/backend_coverage.json"
JUNIT_XML="$OUT_DIR/backend_junit.xml"
RESULTS_JSON="$OUT_DIR/backend_test_results.json"

if [ ! -x "$PYTHON_BIN" ]; then
  echo "Test venv not found at $PYTHON_BIN" >&2
  echo "Create it first, e.g.:" >&2
  echo "  python3 -m venv $BACKEND_DIR/app/tests/.venvTest" >&2
  echo "  $PYTHON_BIN -m pip install -r $BACKEND_DIR/requirements.txt" >&2
  exit 1
fi

mkdir -p "$OUT_DIR"

# Stale __pycache__/.pytest_cache (e.g. left over from a run under a different
# interpreter/mount) can make coverage.py silently record zero hits for a
# subset of files even though their tests pass — inflating "Miss" and tanking
# the reported total. Clearing both before every run keeps the report honest.
find "$BACKEND_DIR" -name "__pycache__" -not -path "*/.venvTest/*" -exec rm -rf {} + 2>/dev/null
rm -rf "$BACKEND_DIR/.pytest_cache"

echo "Running backend test suite with coverage..."
{
  echo '# Backend Test & Coverage Results'
  echo
  echo '```text'
  cd "$BACKEND_DIR" && "$PYTHON_BIN" -m pytest \
    --cov=app --cov-branch --cov-report=term-missing --cov-report="json:$COVERAGE_JSON" \
    --junit-xml="$JUNIT_XML" -v 2>&1
  test_status=$?
  echo '```'
} > "$OUTPUT_FILE"

if [ -f "$JUNIT_XML" ]; then
  "$PYTHON_BIN" "$SCRIPT_DIR/junit_to_json.py" "$JUNIT_XML" "$RESULTS_JSON"
fi

echo "Results saved to $OUTPUT_FILE"
echo "Coverage JSON saved to $COVERAGE_JSON"
echo "Test results JSON saved to $RESULTS_JSON"
exit ${test_status:-1}
