#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PACKAGE_DIR="$SCRIPT_DIR/validation"
FOUNDATION_ONLY=false
SELECTED_RO=""
STRICT=false
RERUN=false

usage() {
  cat <<EOF
Usage: $0 [RO1|RO2|RO3|RO4|RO5] [--strict] [--rerun]
       $0 --foundation-only [--strict]

Without an RO argument, all implemented evaluations run when --rerun is
given. With an RO argument, only that objective's previous evidence is
cleared before its evaluation scripts run inside the isolated, freshly seeded
validation stack.

--rerun is required to clear evidence and re-execute anything. Without it,
the script does not touch the validation stack or any existing evidence at
all — it only regenerates the traceability matrix from whatever evidence is
already on disk and (with --strict) checks it. This is the safe default: a
plain re-invocation, e.g. to check strict status, never clears or overwrites
already-passed, valid evidence by mistake.

--strict refuses to run against a dirty working tree and fails the run when a
claim is left pending, is missing evidence, or has no machine-readable
verdict. Use it for the run whose evidence is cited in the thesis.

With an RO argument, --strict judges only that objective's claims, since the
other objectives are pending merely because they were not executed. The
generated matrix still covers every claim either way. Without an RO argument,
--strict judges all of them, which is the check for the final full run.
EOF
}

ARGS=()
for argument in "$@"; do
  if [[ "$argument" == "--strict" ]]; then
    STRICT=true
  elif [[ "$argument" == "--rerun" ]]; then
    RERUN=true
  else
    ARGS+=("$argument")
  fi
done
set -- "${ARGS[@]+"${ARGS[@]}"}"

if [[ $# -gt 1 ]]; then
  usage >&2
  exit 2
fi

case "${1:-}" in
  "") ;;
  --foundation-only) FOUNDATION_ONLY=true ;;
  --help|-h)
    usage
    exit 0
    ;;
  [Rr][Oo][1-5]) SELECTED_RO="${1,,}" ;;
  *)
    echo "Unknown evaluation selector: ${1}" >&2
    usage >&2
    exit 2
    ;;
esac

if [[ -x "$SCRIPT_DIR/.venv/bin/python3" ]]; then
  PYTHON="$SCRIPT_DIR/.venv/bin/python3"
elif command -v python3 >/dev/null 2>&1; then
  PYTHON="$(command -v python3)"
else
  echo "Python 3 is required." >&2
  exit 2
fi

# The pre-registration requires every evidence file to name the exact commit it
# was produced from. A dirty tree makes that commit ambiguous, so a citable run
# refuses to start rather than recording "dirty: true" after the fact.
#
# Generated evidence under validation/outputs is excluded, and this must stay in
# step with DIRTY_EXCLUDES in validation/common/evidence.py. A run clears its own
# objective's previous evidence and then writes new files, so counting outputs
# would make the tree dirty both before the run (stale evidence) and during it
# (fresh evidence), and no run could ever be strict-clean.
if command -v git >/dev/null 2>&1 && git -C "$SCRIPT_DIR" rev-parse --git-dir >/dev/null 2>&1; then
  GIT_STATUS="$(git -C "$SCRIPT_DIR" status --porcelain -- . ':(exclude)validation/outputs')"
  if [[ -n "$GIT_STATUS" ]]; then
    if [[ "$STRICT" == true ]]; then
      echo "Refusing to run: the working tree has uncommitted changes." >&2
      echo "$GIT_STATUS" >&2
      echo "Commit or stash them so the evidence can name one commit, or drop --strict." >&2
      echo "(Changes under validation/outputs are ignored: this run replaces them.)" >&2
      exit 2
    fi
    echo "WARNING: the working tree is dirty; evidence will record dirty=true and is not citable." >&2
  fi
else
  echo "WARNING: no git metadata found; evidence cannot record a commit." >&2
fi

echo "Verifying pinned evaluation inputs..."
"$PYTHON" "$PACKAGE_DIR/verify_inputs.py"

TRACEABILITY_ARGS=()
if [[ "$STRICT" == true ]]; then
  TRACEABILITY_ARGS+=(--strict)
  # Scope the pass/fail decision to the objective that actually ran. Without
  # this, `run_validations.sh RO1 --strict` would always fail on the pending
  # RO2-RO5 claims, which says nothing about RO1's evidence.
  [[ -n "$SELECTED_RO" ]] && TRACEABILITY_ARGS+=(--strict-scope "${SELECTED_RO^^}")
fi

if [[ "$FOUNDATION_ONLY" == true ]]; then
  echo "Generating claim traceability..."
  "$PYTHON" "$PACKAGE_DIR/claim_traceability.py" "${TRACEABILITY_ARGS[@]+"${TRACEABILITY_ARGS[@]}"}"
  echo "Phase 2 foundation checks completed."
  exit 0
fi

if [[ "$RERUN" != true ]]; then
  echo "No --rerun given: checking existing evidence only, nothing is cleared or re-executed."
  "$PYTHON" "$PACKAGE_DIR/claim_traceability.py" "${TRACEABILITY_ARGS[@]+"${TRACEABILITY_ARGS[@]}"}"
  exit 0
fi

export PYTHONPATH="$SCRIPT_DIR${PYTHONPATH:+:$PYTHONPATH}"

STUDIES=()
RO1_ORDER=(
  ro1_builder_workflow.py
  ro1_competency_questions.py
  ro1_all_class_roundtrip.py
  ro1_external_tool_checks.py
  ro1_template_oracle.py
  ro1_conformance_reasoning.py
  ro1_semantics.py
)
if [[ -z "$SELECTED_RO" || "$SELECTED_RO" == "ro1" ]]; then
  for name in "${RO1_ORDER[@]}"; do
    [[ -f "$PACKAGE_DIR/$name" ]] && STUDIES+=("$PACKAGE_DIR/$name")
  done
fi
if [[ -z "$SELECTED_RO" ]]; then
  mapfile -t OTHER_STUDIES < <(
    find "$PACKAGE_DIR" -maxdepth 1 -type f -name 'ro[2-5]_*.py' -print | sort
  )
  STUDIES+=("${OTHER_STUDIES[@]}")
elif [[ "$SELECTED_RO" != "ro1" ]]; then
  mapfile -t SELECTED_STUDIES < <(
    find "$PACKAGE_DIR" -maxdepth 1 -type f -name "${SELECTED_RO}_*.py" -print | sort
  )
  STUDIES+=("${SELECTED_STUDIES[@]}")
fi
if [[ ${#STUDIES[@]} -eq 0 ]]; then
  if [[ -n "$SELECTED_RO" ]]; then
    echo "No evaluation scripts are implemented for ${SELECTED_RO^^}." >&2
    exit 2
  fi
  echo "No RO-specific studies are implemented yet; foundation checks completed."
  exit 0
fi

if [[ -n "$SELECTED_RO" ]]; then
  echo "Selected evaluation: ${SELECTED_RO^^} (${#STUDIES[@]} script(s))."
  echo "Clearing stale ${SELECTED_RO^^} evidence..."
  "$PYTHON" "$PACKAGE_DIR/clear_ro_outputs.py" "$SELECTED_RO"
else
  echo "Selected evaluation: all implemented ROs (${#STUDIES[@]} script(s))."
  # Clear the evidence of every objective that is about to run, and only those.
  # Leaving it in place would let a study that crashes halfway keep the previous
  # run's JSON on disk, where traceability would read its old verdict as current.
  # Objectives with no implemented study keep whatever they have.
  declare -A RUNNING_ROS=()
  for study in "${STUDIES[@]}"; do
    name="$(basename "$study")"
    [[ "$name" =~ ^(ro[1-5])_ ]] && RUNNING_ROS["${BASH_REMATCH[1]}"]=1
  done
  for ro in $(printf '%s\n' "${!RUNNING_ROS[@]}" | sort); do
    echo "Clearing stale ${ro^^} evidence..."
    "$PYTHON" "$PACKAGE_DIR/clear_ro_outputs.py" "$ro"
  done
fi

echo "Generating claim traceability..."
# Not strict here: before the studies run, pending verdicts are expected.
"$PYTHON" "$PACKAGE_DIR/claim_traceability.py"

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
export ARROWMAPPER_VALIDATION_GRAPHDB_URL="${ARROWMAPPER_VALIDATION_GRAPHDB_URL:-http://localhost:7300}"
export ARROWMAPPER_VALIDATION_PCA_RDL_REPOSITORY="${ARROWMAPPER_VALIDATION_PCA_RDL_REPOSITORY:-pca_rdl_validation_test}"

if [[ -z "$SELECTED_RO" || "$SELECTED_RO" == "ro1" ]]; then
  if [[ "${ARROWMAPPER_VALIDATION_SKIP_TOOL_BOOTSTRAP:-0}" != "1" ]]; then
    echo "Installing and verifying pinned validation tools..."
    ROBOT_JAR="$($PYTHON "$PACKAGE_DIR/bootstrap_tools.py")"
    export ARROWMAPPER_ROBOT_JAR="$ROBOT_JAR"
  else
    export ARROWMAPPER_ROBOT_JAR="${ARROWMAPPER_ROBOT_JAR:-$SCRIPT_DIR/.tools/robot-1.9.10.jar}"
  fi
  export ARROWMAPPER_RO1_BROWSER="${ARROWMAPPER_RO1_BROWSER:-1}"
  export ARROWMAPPER_RO1_OOPS="${ARROWMAPPER_RO1_OOPS:-1}"
fi

"$PYTHON" -c \
  "from validation.common.test_database import require_test_database; require_test_database()"

stop_validation_stack() {
  if [[ "${ARROWMAPPER_VALIDATION_KEEP_STACK:-0}" != "1" ]]; then
    docker compose "${COMPOSE_ARGS[@]}" down
  fi
}
trap stop_validation_stack EXIT

echo "Starting isolated validation stack..."
docker compose "${COMPOSE_ARGS[@]}" down --volumes --remove-orphans >/dev/null 2>&1 || true
docker compose "${COMPOSE_ARGS[@]}" up -d --build --wait --wait-timeout 300

echo "Creating validation companies and users..."
PYTHONPATH="$SCRIPT_DIR" "$PYTHON" "$PACKAGE_DIR/seed_test_data.py"

failed=0
for study in "${STUDIES[@]}"; do
  echo "Running $(basename "$study")..."
  "$PYTHON" "$study" || failed=1
done

echo "Regenerating claim traceability after study execution..."
"$PYTHON" "$PACKAGE_DIR/claim_traceability.py" "${TRACEABILITY_ARGS[@]+"${TRACEABILITY_ARGS[@]}"}" || failed=1
exit "$failed"
