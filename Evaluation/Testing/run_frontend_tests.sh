#!/usr/bin/env bash
# Runs the full frontend Jest suite (with coverage) and writes the complete,
# unabridged output plus machine-readable coverage/test-result JSON files to
# Evaluation/Test_coverage/.
#
# Usage:
#   ./run_frontend_tests.sh
#
# Prereqs: frontend-react/node_modules installed (npm install).
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "$SCRIPT_DIR")"
FRONTEND_DIR="$REPO_ROOT/frontend-react"
OUT_DIR="$SCRIPT_DIR/Test_coverage"
OUTPUT_FILE="$OUT_DIR/frontend_test_results.md"
RESULTS_JSON="$OUT_DIR/frontend_test_results.json"
COVERAGE_JSON="$OUT_DIR/frontend_coverage.json"

if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
  echo "node_modules not found at $FRONTEND_DIR/node_modules" >&2
  echo "Run 'npm install' in $FRONTEND_DIR first." >&2
  exit 1
fi

mkdir -p "$OUT_DIR"

echo "Running frontend test suite with coverage..."
{
  echo '# Frontend Test & Coverage Results'
  echo
  echo '```text'
  cd "$FRONTEND_DIR" && npx react-scripts test \
    --coverage --coverageReporters=text --coverageReporters=json-summary \
    --watchAll=false --json --outputFile="$RESULTS_JSON" 2>&1
  test_status=$?
  echo '```'
} > "$OUTPUT_FILE"

if [ -f "$FRONTEND_DIR/coverage/coverage-summary.json" ]; then
  cp "$FRONTEND_DIR/coverage/coverage-summary.json" "$COVERAGE_JSON"
fi

echo "Results saved to $OUTPUT_FILE"
echo "Test results JSON saved to $RESULTS_JSON"
echo "Coverage JSON saved to $COVERAGE_JSON"
exit ${test_status:-1}
