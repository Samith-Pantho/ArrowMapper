#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PACKAGE_DIR="$SCRIPT_DIR/validation"
FOUNDATION_ONLY=false

if [[ "${1:-}" == "--foundation-only" ]]; then
  FOUNDATION_ONLY=true
elif [[ $# -gt 0 ]]; then
  echo "Usage: $0 [--foundation-only]" >&2
  exit 2
fi

if [[ -x "$SCRIPT_DIR/.venv/bin/python3" ]]; then
  PYTHON="$SCRIPT_DIR/.venv/bin/python3"
elif command -v python3 >/dev/null 2>&1; then
  PYTHON="$(command -v python3)"
else
  echo "Python 3 is required." >&2
  exit 2
fi

echo "Verifying pinned evaluation inputs..."
"$PYTHON" "$PACKAGE_DIR/verify_inputs.py"

echo "Generating claim traceability..."
"$PYTHON" "$PACKAGE_DIR/claim_traceability.py"

if [[ "$FOUNDATION_ONLY" == true ]]; then
  echo "Phase 2 foundation checks completed."
  exit 0
fi

mapfile -t STUDIES < <(find "$PACKAGE_DIR" -maxdepth 1 -type f -name 'ro[1-5]_*.py' -print | sort)
if [[ ${#STUDIES[@]} -eq 0 ]]; then
  echo "No RO-specific studies are implemented yet; foundation checks completed."
  exit 0
fi

if ! docker compose version >/dev/null 2>&1; then
  echo "Docker Compose is required for database-backed ArrowMapper evaluations." >&2
  exit 2
fi

COMPOSE_FILE="$SCRIPT_DIR/docker-compose.validation.yml"
COMPOSE_PROJECT="arrowmapper-validation"
COMPOSE_ARGS=(-p "$COMPOSE_PROJECT" -f "$COMPOSE_FILE" --profile validation)

export ARROWMAPPER_VALIDATION_MODE=1
export ARROWMAPPER_VALIDATION_DATABASE_URL="${ARROWMAPPER_VALIDATION_DATABASE_URL:-postgresql://arrow_mapper_test:arrow_mapper_test_pass@localhost:55432/arrow_mapper_validation_test}"
export ARROWMAPPER_VALIDATION_API_URL="${ARROWMAPPER_VALIDATION_API_URL:-http://localhost:8100}"
export ARROWMAPPER_VALIDATION_FRONTEND_URL="${ARROWMAPPER_VALIDATION_FRONTEND_URL:-http://localhost:5100}"

PYTHONPATH="$SCRIPT_DIR" "$PYTHON" -c \
  "from validation.common.test_database import require_test_database; require_test_database()"

stop_validation_stack() {
  if [[ "${ARROWMAPPER_VALIDATION_KEEP_STACK:-0}" != "1" ]]; then
    docker compose "${COMPOSE_ARGS[@]}" down
  fi
}
trap stop_validation_stack EXIT

echo "Starting isolated validation stack..."
docker compose "${COMPOSE_ARGS[@]}" up -d --build --wait --wait-timeout 300

echo "Creating validation companies and users..."
PYTHONPATH="$SCRIPT_DIR" "$PYTHON" "$PACKAGE_DIR/seed_test_data.py"

failed=0
for study in "${STUDIES[@]}"; do
  echo "Running $(basename "$study")..."
  "$PYTHON" "$study" || failed=1
done

echo "Regenerating claim traceability after study execution..."
"$PYTHON" "$PACKAGE_DIR/claim_traceability.py" || failed=1
exit "$failed"
