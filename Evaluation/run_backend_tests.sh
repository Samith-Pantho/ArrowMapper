#!/usr/bin/env bash
# Runs the full backend pytest suite (with coverage) and writes the complete,
# unabridged output to Evaluation/backend_test_results.md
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
OUTPUT_FILE="$SCRIPT_DIR/backend_test_results.md"

if [ ! -x "$PYTHON_BIN" ]; then
  echo "Test venv not found at $PYTHON_BIN" >&2
  echo "Create it first, e.g.:" >&2
  echo "  python3 -m venv $BACKEND_DIR/app/tests/.venvTest" >&2
  echo "  $PYTHON_BIN -m pip install -r $BACKEND_DIR/requirements.txt" >&2
  exit 1
fi

echo "Running backend test suite with coverage..."
{
  echo '# Backend Test & Coverage Results'
  echo
  echo '```text'
  cd "$BACKEND_DIR" && "$PYTHON_BIN" -m pytest --cov=app --cov-report=term-missing -v 2>&1
  test_status=$?
  echo '```'
} > "$OUTPUT_FILE"

echo "Results saved to $OUTPUT_FILE"
exit ${test_status:-1}
