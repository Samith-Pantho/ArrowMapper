#!/usr/bin/env bash
# Runs the full frontend Jest suite (with coverage) and writes the complete,
# unabridged output to Evaluation/frontend_test_results.md
#
# Usage:
#   ./run_frontend_tests.sh
#
# Prereqs: frontend-react/node_modules installed (npm install).
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "$SCRIPT_DIR")"
FRONTEND_DIR="$REPO_ROOT/frontend-react"
OUTPUT_FILE="$SCRIPT_DIR/frontend_test_results.md"

if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
  echo "node_modules not found at $FRONTEND_DIR/node_modules" >&2
  echo "Run 'npm install' in $FRONTEND_DIR first." >&2
  exit 1
fi

echo "Running frontend test suite with coverage..."
{
  echo '# Frontend Test & Coverage Results'
  echo
  echo '```text'
  cd "$FRONTEND_DIR" && npx react-scripts test --coverage --coverageReporters=text --watchAll=false 2>&1
  test_status=$?
  echo '```'
} > "$OUTPUT_FILE"

echo "Results saved to $OUTPUT_FILE"
exit ${test_status:-1}
