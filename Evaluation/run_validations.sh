#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PACKAGE_DIR="$SCRIPT_DIR/validation"
FOUNDATION_ONLY=false
SELECTED_RO=""
STRICT=false
RERUN=false
FROM_STEP=""

usage() {
  cat <<EOF
Usage: $0 [RO1|RO2|RO3|RO4|RO5|SUPPORTING|SUPPORTING-ISOLATION|SUPPORTING-DEPLOY] [--strict] [--rerun] [--from STEP]
       $0 --strict --rerun --from RO<n>[.STEP]
       $0 --foundation-only [--strict]

Without an RO argument, all implemented evaluations run when --rerun is
given, RO1 to RO5 first, then the supporting properties last, because each of
them brings up and tears down a stack of its own.

Each supporting study is isolated the way each objective is: tenant isolation
runs in the Compose project arrowmapper-validation-isolation on ports
8160/7360/55492/5160 with the container suffix _isolation, and single-command
deployment in arrowmapper-validation-deploy on 8170/7370/55502/5170 with the
suffix _deploy. Both bring their stack up from one docker compose up -d, seed the
five fixture companies through the application API and remove the stack when they
end, so neither shares a database, a store, a port or a container with the other
or with any objective. SUPPORTING-ISOLATION and SUPPORTING-DEPLOY run one of them
on its own, clearing only that study's evidence; with --strict they are judged on
that study's own claim.

With an RO argument, only that objective's previous evidence is
cleared before its evaluation scripts run inside the isolated, freshly seeded
validation stack.

--rerun is required to clear evidence and re-execute anything. Without it,
the script does not touch the validation stack or any existing evidence at
all — it only regenerates the traceability matrix from whatever evidence is
already on disk and (with --strict) checks it. This is the safe default: a
plain re-invocation, e.g. to check strict status, never clears or overwrites
already-passed, valid evidence by mistake.

--strict fails the run when a claim is left pending, is missing evidence, or
has no machine-readable verdict. Use it for the run whose evidence is cited
in the thesis.

With an RO argument, --strict judges only that objective's claims, since the
other objectives are pending merely because they were not executed. The
generated matrix still covers every claim either way. Without an RO argument,
--strict judges all of them, which is the check for the final full run.

A run with an RO argument gets its own isolated stack, so objectives can run
in parallel: its own Compose project (arrowmapper-validation-roN), its own
container, volume and network names (..._backend_ro1, ..._graphdb_data_ro1,
..._network_ro1), and its own host ports, offset by ten times the objective
number, so RO1 uses 8110/7310/55442/5110 and RO2 uses 8120/7320/55452/5120. The
supporting studies need no stack from the runner, because each starts its own.
Only the published host port changes; each container keeps its ordinary
internal port on its own network. Nothing is shared between them, including evidence,
since each clears only outputs/roN/. A run without an RO argument keeps the
base ports and unsuffixed names and can run beside a selected one. Export
ARROWMAPPER_VALIDATION_BACKEND_PORT, ..._GRAPHDB_PORT, ..._POSTGRES_PORT or
..._FRONTEND_PORT to override a computed port. Every parallel stack runs its
own 4 GB-heap GraphDB, so check the host has memory for all of them.

RO4 runs its studies side by side, each on a stack of its own: the state machine (then the
invariants, which read its output), the validation gate, the transaction-failure study and the
concurrency study. How many stacks run at once is worked out from the machine: 80% of its cores
and of the memory it has free, at most one stack per study (validation/parallel_slots.py), and
a study that has to wait starts when a stack is free. ARROWMAPPER_RO4_PARALLEL=0 runs them one
after another on the shared stack, as before; ARROWMAPPER_RO4_STACK_MEMORY_GIB changes the memory
one stack is taken to need (default 3).

Sharded objectives. Unless ARROWMAPPER_PARALLEL=0, each objective RO1 to RO5 runs as a pipeline of
sequential workers (validation/shard_runner.py). A worker is a stack of its own (database, GraphDB and
backend) that runs the studies of its share of the ten registered seeds one after another. How many
workers there are is worked out from the machine each time: 90% of its cores and of the memory Docker
has free, and never more than there are seeds (ARROWMAPPER_STACK_MEMORY_GIB changes the memory one stack
is taken to need, default 2; ARROWMAPPER_MAX_WORKERS caps the pool). When the workers have all finished
the objective merges their results into the evidence files an undivided run writes, and only then does
the next objective start. The ROBOT checks of RO1 are divided over host processes instead, and run with
a serial GC and C1-only JIT (ARROWMAPPER_ROBOT_JVM_FLAGS changes them). Every seed is measured on a store
holding only its own uploads, so the result does not depend on the number of workers. The log of each
objective, logs/roN/roN_scheduler.log, says when every worker started and finished, and what the pool
was sized from. ARROWMAPPER_SEED_INDEXES=0,1,2 runs only those seeds (the evidence stays pending), and
ARROWMAPPER_PARALLEL=0 returns to one shared stack and one study after another.

RO4 runs its concurrency study twice. The backend is restarted with
docker-compose.validation.ro4-workers.yml between the two passes, so the same
study is measured under one uvicorn worker (the deployed behaviour) and under four
(the configuration that exercises the version-number race), and the deployed
configuration is restored afterwards.

Every study (RO1 to RO5 and supporting) logs lines of the form  time | RO | study | details,
whenever it changes stage and at least once a minute while it works, and whatever it prints
becomes a line in the same format, and refreshes validation/logs/<ro>/<study>.status.json
every 15 seconds from a background thread, even while it waits inside a container
restart. To see whether a study is running, from Evaluation/ run
    python -m validation.common.ro4_log                      (every logged study)
    python -m validation.common.ro4_log --ro 5               (one objective, 1 to 5)
    python -m validation.common.ro4_log --ro supporting      (the supporting studies only)
    python -m validation.common.ro4_log --watch              (until interrupted)
It reports each study as RUNNING, STALLED (a live process whose heartbeat stopped),
DEAD (the process is gone and left no final state), FINISHED or FAILED. The logs are
not evidence and are ignored by version control.

After every --rerun, and on a plain evidence check, finalize_outputs.py validates
each evidence file against config/evidence_schema.json and its checksum sidecar,
and writes the Markdown summaries, the evidence index, the figures and the final
manifest with per-study verdicts to outputs/supporting/. The traceability matrix is
then generated once more, last, so the verdicts and checksums it records are the
ones the frozen evidence supports.

--from STEP resumes a partial run of a single RO starting at STEP instead of
from the beginning, reusing the earlier steps' already-written evidence as-is
rather than regenerating it. STEP is either a script's basename (e.g.
ro1_external_tool_checks.py, .py optional) or its 1-based position in that
RO's order (e.g. 4). Requires --rerun and a single RO argument. It works for
any objective: RO1, RO2, and RO3 resume within their declared step order, and an
objective without one resumes within its filename order, which is the order an
all-RO run uses anyway. Each resumed script's outputs must be registered in
clear_ro_outputs.py so the run knows what to clear; an unregistered script is
refused by name rather than resumed with stale evidence left behind. Only the
output owned by the resumed steps is cleared; earlier steps' evidence,
artifacts, and checksums are left untouched. Caveat: nothing checks that
registered config (seeds.yaml, mutation_operators.yaml, preregistration.yaml,
...) is unchanged since the step being resumed from last ran — editing config
and then resuming mixes two registered configurations into one run's
evidence; re-run from the start after a config change instead.

--from RO<n> or --from RO<n>.STEP, with no RO argument, continues a full run. The
objectives before the named one are only checked, as $0 RO1 --strict would
check them, and nothing of theirs is cleared or re-executed. The named objective
and every later one, supporting studies last, are cleared and re-run, so
$0 --strict --rerun --from RO2 checks RO1 and re-runs RO2 to the end. With
.STEP (a script basename, .py optional, or a 1-based position in that objective's
order) the objective's earlier steps are only checked too: the existing evidence
of those steps must exist, match its checksum and not be pending or not_supported.
--from RO2.ro2_unit_entailment therefore checks RO1 and ro2_selection_correctness,
then re-runs ro2_unit_entailment, the rest of RO2, and RO3 to the supporting
studies. A failed check stops the run before anything is cleared. With --strict
the final decision covers every claim, as a full run does.
EOF
}

ARGS=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --strict)
      STRICT=true
      shift
      ;;
    --rerun)
      RERUN=true
      shift
      ;;
    --from)
      if [[ $# -lt 2 ]]; then
        echo "--from requires a value (a script name or step number)." >&2
        usage >&2
        exit 2
      fi
      FROM_STEP="$2"
      shift 2
      ;;
    *)
      ARGS+=("$1")
      shift
      ;;
  esac
done
set -- "${ARGS[@]+"${ARGS[@]}"}"

if [[ $# -gt 1 ]]; then
  usage >&2
  exit 2
fi

# One supporting study, selected on its own. Each owns a stack, so selecting one
# means running one script and clearing only that script's evidence.
SELECTED_SUPPORTING_STUDY=""
SELECTOR="${1:-}"
case "${SELECTOR,,}" in
  "") ;;
  --foundation-only) FOUNDATION_ONLY=true ;;
  --help|-h)
    usage
    exit 0
    ;;
  ro[1-5]|supporting) SELECTED_RO="${SELECTOR,,}" ;;
  supporting-isolation)
    SELECTED_RO="supporting"
    SELECTED_SUPPORTING_STUDY="supporting_tenant_isolation.py"
    ;;
  supporting-deploy|supporting-deployment)
    SELECTED_RO="supporting"
    SELECTED_SUPPORTING_STUDY="supporting_single_command_deployment.py"
    ;;
  *)
    echo "Unknown evaluation selector: ${SELECTOR}" >&2
    usage >&2
    exit 2
    ;;
esac

# Without an RO argument, --from names where a full run continues: RO<n> or RO<n>.STEP.
FROM_RO=""
FROM_RO_STEP=""
if [[ -n "$FROM_STEP" && -z "$SELECTED_RO" && "$FOUNDATION_ONLY" != true ]]; then
  if [[ "${FROM_STEP,,}" =~ ^(ro[1-5]|supporting)(\.(.+))?$ ]]; then
    FROM_RO="${BASH_REMATCH[1]}"
    FROM_RO_STEP="${BASH_REMATCH[3]}"
  else
    echo "--from without an RO argument takes RO<n> or RO<n>.STEP, for example RO2 or RO2.ro2_unit_entailment." >&2
    exit 2
  fi
fi

if [[ -n "$FROM_STEP" ]]; then
  if [[ -z "$SELECTED_RO" && -z "$FROM_RO" ]]; then
    echo "--from requires an RO argument, or RO<n>[.STEP] as its value to continue a full run." >&2
    exit 2
  fi
  if [[ "$RERUN" != true ]]; then
    echo "--from requires --rerun." >&2
    exit 2
  fi
  if [[ -n "$SELECTED_SUPPORTING_STUDY" ]]; then
    echo "--from has nothing to resume within: ${SELECTOR} already selects a single study." >&2
    exit 2
  fi
fi

if [[ -x "$SCRIPT_DIR/.venv/bin/python3" ]]; then
  PYTHON="$SCRIPT_DIR/.venv/bin/python3"
elif [[ -x "$SCRIPT_DIR/.venv/Scripts/python.exe" ]]; then
  # Native Windows virtual environments use Scripts/ rather than bin/.
  # Prefer this interpreter when the runner is launched from Git Bash.
  PYTHON="$SCRIPT_DIR/.venv/Scripts/python.exe"
elif command -v python3 >/dev/null 2>&1; then
  PYTHON="$(command -v python3)"
else
  echo "Python 3 is required." >&2
  exit 2
fi

echo "Verifying pinned evaluation inputs..."
VERIFY_ARGS=()
# Only the studies about to run have to match their registered hashes; with no selector, all of them.
[[ -n "$SELECTED_RO" ]] && VERIFY_ARGS+=(--study "E-${SELECTED_RO^^}")
"$PYTHON" "$PACKAGE_DIR/verify_inputs.py" "${VERIFY_ARGS[@]+"${VERIFY_ARGS[@]}"}"

TRACEABILITY_ARGS=()
if [[ "$STRICT" == true ]]; then
  TRACEABILITY_ARGS+=(--strict)
  # Scope the pass/fail decision to the objective that actually ran. Without
  # this, `run_validations.sh RO1 --strict` would always fail on the pending
  # RO2-RO5 claims, which says nothing about RO1's evidence.
  [[ -n "$SELECTED_RO" ]] && TRACEABILITY_ARGS+=(--strict-scope "${SELECTED_RO^^}")
  # One supporting study owns one claim, so a run of one of them is judged on
  # that claim rather than on the other study's, which nobody ran.
  case "$SELECTED_SUPPORTING_STUDY" in
    supporting_tenant_isolation.py) TRACEABILITY_ARGS+=(--strict-claim C-TENANT-ISOLATION) ;;
    supporting_single_command_deployment.py) TRACEABILITY_ARGS+=(--strict-claim C-SINGLE-COMMAND) ;;
  esac
fi

if [[ "$FOUNDATION_ONLY" == true ]]; then
  echo "Generating claim traceability..."
  "$PYTHON" "$PACKAGE_DIR/claim_traceability.py" "${TRACEABILITY_ARGS[@]+"${TRACEABILITY_ARGS[@]}"}"
  echo "Phase 2 foundation checks completed."
  exit 0
fi

if [[ "$RERUN" != true ]]; then
  echo "No --rerun given: checking existing evidence only, nothing is cleared or re-executed."
  "$PYTHON" "$PACKAGE_DIR/claim_traceability.py"
  echo "Validating evidence and writing the final manifest..."
  "$PYTHON" "$PACKAGE_DIR/finalize_outputs.py"
  echo "Generating the claim traceability matrix over the frozen evidence..."
  "$PYTHON" "$PACKAGE_DIR/claim_traceability.py" "${TRACEABILITY_ARGS[@]+"${TRACEABILITY_ARGS[@]}"}"
  exit 0
fi

export PYTHONPATH="$SCRIPT_DIR${PYTHONPATH:+:$PYTHONPATH}"

# Resolves --from's value (a script basename, .py optional, or a 1-based
# position) against the named order array and echoes the 1-based index on
# success. Called once $SELECTED_RO's own order array exists.
resolve_from_index() {
  local -n order_ref="$1"  # name of an array variable, not its contents
  local want="$2"
  local want_name="${want%.py}.py"
  local index=0
  for name in "${order_ref[@]}"; do
    index=$((index + 1))
    if [[ "$name" == "$want_name" || "$index" == "$want" ]]; then
      echo "$index"
      return 0
    fi
  done
  return 1
}

STUDIES=()
RESUME_SCRIPTS=()
# RO1, RO2, and RO3 declare their order because their steps feed each other: RO1's
# later steps read the first step's manifest and modules, and RO2's cost model
# reads the walkthrough's CSV, and RO3's differentials and ablation read the
# primary tuple-level observations. An objective with no such dependency needs no
# declared array -- `ro_order` falls back to filename order for it, which is
# what an all-RO run already used, so --from works there on the same terms.
RO1_ORDER=(
  ro1_builder_workflow.py
  ro1_competency_questions.py
  ro1_all_class_roundtrip.py
  ro1_external_tool_checks.py
  ro1_template_oracle.py
  ro1_conformance_reasoning.py
  ro1_semantics.py
)
RO2_ORDER=(
  ro2_selection_correctness.py
  ro2_unit_entailment.py
  ro2_walkthrough_repeated.py
  ro2_klm_model.py
)
RO3_ORDER=(
  ro3_validation_effectiveness.py
  ro3_metamorphic_relations.py
  ro3_layer_ablation.py
  ro3_shacl_differential.py
  ro3_iri_differential.py
)
RO4_ORDER=(
  ro4_state_machine.py
  ro4_invariants.py
  ro4_validation_gate.py
  ro4_transaction_failure.py
  ro4_concurrent_save.py
)
# RO5 builds its own fixture in the first study. The export, privacy and consumer
# studies read what it saved, and ro5_export_contract.py is the last to need the
# application, so it clears the documents before it ends.
RO5_ORDER=(
  ro5_comparison_metamorphic.py
  ro5_export_contract.py
  ro5_export_privacy.py
  ro5_independent_consumer.py
)
# Each supporting study brings up and tears down a stack of its own, so both run
# after every objective, and neither needs the shared stack. Single-command
# deployment goes last, because it rebuilds its stack twenty times.
SUPPORTING_ORDER=(
  supporting_tenant_isolation.py
  supporting_single_command_deployment.py
)
SUPPORTING_OWN_STACK=(
  supporting_tenant_isolation.py
  supporting_single_command_deployment.py
)

# Declared orders are dependency contracts. A misspelled or missing step must
# fail before evidence is cleared; silently skipping it could leave a plausible
# but incomplete objective result.
for declared_ro in RO1 RO2 RO3 RO4 RO5 SUPPORTING; do
  declare -n declared_order="${declared_ro}_ORDER"
  for declared_script in "${declared_order[@]}"; do
    if [[ ! -f "$PACKAGE_DIR/$declared_script" ]]; then
      echo "$declared_ro declares missing study script: $declared_script" >&2
      exit 2
    fi
  done
done

# Echoes one objective's script basenames, in run order, one per line.
ro_order() {
  local ro="$1"
  local declared="${ro^^}_ORDER"
  if declare -p "$declared" >/dev/null 2>&1; then
    declare -n declared_ref="$declared"
    printf '%s\n' "${declared_ref[@]}"
  else
    find "$PACKAGE_DIR" -maxdepth 1 -type f -name "${ro}_*.py" -print | sort | sed 's#.*/##'
  fi
}

# Appends one objective's scripts from `start` onward, skipping any that are not
# implemented yet. RESUME_SCRIPTS collects the basenames whose evidence this run
# owns and must therefore clear; it stays empty unless --from was given, which
# requires a single selected objective.
add_studies() {
  local ro="$1" start="$2"
  local index=0 name
  while read -r name; do
    index=$((index + 1))
    # A single selected supporting study runs alone: it owns its stack and its
    # evidence, so the other one is neither cleared nor re-executed.
    if [[ -n "$SELECTED_SUPPORTING_STUDY" && "$ro" == "supporting" && "$name" != "$SELECTED_SUPPORTING_STUDY" ]]; then
      continue
    fi
    if (( index >= start )) && [[ -f "$PACKAGE_DIR/$name" ]]; then
      STUDIES+=("$PACKAGE_DIR/$name")
      [[ -n "$FROM_STEP" && "$ro" == "$RESUME_RO" ]] && RESUME_SCRIPTS+=("$name")
    fi
  done < <(ro_order "$ro")
  return 0
}

# Whether the RO4 studies run side by side, each on a stack of its own.
ro4_runs_in_parallel() {
  [[ "${ARROWMAPPER_RO4_PARALLEL:-1}" != "0" ]]
}

# Whether a study brings up its own stack, so the runner must not start one for it.
owns_its_stack() {
  local name="$1" candidate
  if [[ "$name" =~ ^ro4_ ]] && ro4_runs_in_parallel; then
    return 0
  fi
  for candidate in "${SUPPORTING_OWN_STACK[@]}"; do
    [[ "$name" == "$candidate" ]] && return 0
  done
  return 1
}

FROM_INDEX=1
# The objective being resumed, and the step within it: the selected one, or the one a
# full run continues from.
RESUME_RO="${SELECTED_RO:-$FROM_RO}"
RESUME_STEP="$FROM_STEP"
[[ -n "$FROM_RO" ]] && RESUME_STEP="$FROM_RO_STEP"
if [[ -n "$RESUME_RO" && -n "$FROM_STEP" ]]; then
  mapfile -t SELECTED_ORDER < <(ro_order "$RESUME_RO")
  if [[ ${#SELECTED_ORDER[@]} -eq 0 ]]; then
    echo "No evaluation scripts are implemented for ${RESUME_RO^^}, so there is nothing to resume." >&2
    exit 2
  fi
fi
if [[ -n "$RESUME_STEP" ]]; then
  if ! FROM_INDEX="$(resolve_from_index SELECTED_ORDER "$RESUME_STEP")"; then
    echo "Unknown --from step '$RESUME_STEP' for ${RESUME_RO^^}. Valid steps:" >&2
    index=0
    for name in "${SELECTED_ORDER[@]}"; do
      index=$((index + 1))
      echo "  $index: $name" >&2
    done
    exit 2
  fi
fi

if [[ -n "$SELECTED_RO" ]]; then
  add_studies "$SELECTED_RO" "$FROM_INDEX"
else
  # A full run, or one continued from an objective: the earlier ones are not run.
  started=false
  [[ -z "$FROM_RO" ]] && started=true
  for ro in ro1 ro2 ro3 ro4 ro5 supporting; do
    if [[ "$ro" == "$FROM_RO" ]]; then
      started=true
      add_studies "$ro" "$FROM_INDEX"
    elif [[ "$started" == true ]]; then
      add_studies "$ro" 1
    fi
  done
fi
if [[ ${#STUDIES[@]} -eq 0 ]]; then
  if [[ -n "$SELECTED_RO" ]]; then
    echo "No evaluation scripts are implemented for ${SELECTED_RO^^}." >&2
    exit 2
  fi
  echo "No RO-specific studies are implemented yet; foundation checks completed."
  exit 0
fi

# Continuing a full run: what comes before the starting point is only checked, the way
# `run_validations.sh RO<n> --strict` checks it, and a failed check stops the run before
# anything is cleared, because a later study would otherwise be judged on top of it.
if [[ -n "$FROM_RO" ]]; then
  checks_ok=true
  echo "Checking the evidence before ${FROM_RO^^}${RESUME_STEP:+ step ${FROM_INDEX} (${RESUME_SCRIPTS[0]})}; nothing of it is cleared or re-executed."
  "$PYTHON" "$PACKAGE_DIR/claim_traceability.py" || checks_ok=false
  for earlier in ro1 ro2 ro3 ro4 ro5 supporting; do
    [[ "$earlier" == "$FROM_RO" ]] && break
    echo "Checking ${earlier^^} evidence (strict)..."
    "$PYTHON" "$PACKAGE_DIR/claim_traceability.py" --strict --strict-scope "${earlier^^}" || checks_ok=false
  done
  if (( FROM_INDEX > 1 )); then
    reused=("${SELECTED_ORDER[@]:0:$((FROM_INDEX - 1))}")
    echo "Checking the existing ${FROM_RO^^} evidence of: ${reused[*]}..."
    "$PYTHON" "$PACKAGE_DIR/clear_ro_outputs.py" "$FROM_RO" --verify "${reused[@]}" || checks_ok=false
  fi
  if [[ "$checks_ok" != true ]]; then
    echo "The evidence before the starting point is not usable as it is, so nothing was cleared or re-run." >&2
    exit 1
  fi
fi

if [[ -n "$SELECTED_RO" ]]; then
  echo "Selected evaluation: ${SELECTED_RO^^} (${#STUDIES[@]} script(s))."
  if [[ -n "$FROM_STEP" ]]; then
    reused=("${SELECTED_ORDER[@]:0:$((FROM_INDEX - 1))}")
    echo "Resuming ${SELECTED_RO^^} from ${RESUME_SCRIPTS[0]} (step ${FROM_INDEX}/${#SELECTED_ORDER[@]}); reusing existing output from: ${reused[*]:-(none)}."
    echo "Clearing stale ${SELECTED_RO^^} evidence for: ${RESUME_SCRIPTS[*]}..."
    "$PYTHON" "$PACKAGE_DIR/clear_ro_outputs.py" "$SELECTED_RO" --only "${RESUME_SCRIPTS[@]}"
  elif [[ -n "$SELECTED_SUPPORTING_STUDY" ]]; then
    echo "Clearing stale evidence for ${SELECTED_SUPPORTING_STUDY}..."
    "$PYTHON" "$PACKAGE_DIR/clear_ro_outputs.py" "$SELECTED_RO" --only "$SELECTED_SUPPORTING_STUDY"
  else
    echo "Clearing stale ${SELECTED_RO^^} evidence..."
    "$PYTHON" "$PACKAGE_DIR/clear_ro_outputs.py" "$SELECTED_RO"
  fi
else
  echo "Selected evaluation: all implemented ROs (${#STUDIES[@]} script(s))."
  if [[ -n "$FROM_RO" ]]; then
    reused=("${SELECTED_ORDER[@]:0:$((FROM_INDEX - 1))}")
    echo "Continuing from ${FROM_RO^^}${RESUME_STEP:+ step ${FROM_INDEX} (${RESUME_SCRIPTS[0]})}; reusing existing ${FROM_RO^^} output from: ${reused[*]:-(none)}."
  fi
  # Clear the evidence of every objective that is about to run, and only those.
  # Leaving it in place would let a study that crashes halfway keep the previous
  # run's JSON on disk, where traceability would read its old verdict as current.
  # Objectives with no implemented study keep whatever they have.
  declare -A RUNNING_ROS=()
  for study in "${STUDIES[@]}"; do
    name="$(basename "$study")"
    [[ "$name" =~ ^(ro[1-5]|supporting)_ ]] && RUNNING_ROS["${BASH_REMATCH[1]}"]=1
  done
  for ro in $(printf '%s\n' "${!RUNNING_ROS[@]}" | sort); do
    if [[ "$ro" == "$FROM_RO" ]] && (( FROM_INDEX > 1 )); then
      echo "Clearing stale ${ro^^} evidence for: ${RESUME_SCRIPTS[*]}..."
      "$PYTHON" "$PACKAGE_DIR/clear_ro_outputs.py" "$ro" --only "${RESUME_SCRIPTS[@]}"
    else
      echo "Clearing stale ${ro^^} evidence..."
      "$PYTHON" "$PACKAGE_DIR/clear_ro_outputs.py" "$ro"
    fi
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

# A selected objective gets its own stack, so two objectives can run at the same
# time without sharing anything: its own Compose project (which namespaces the
# volumes and network), its own container names, and its own host ports. The
# objectives do not share evidence either -- each clears only outputs/roN/ --
# so RO1 and RO2 are independent runs rather than one run split in two.
#
# The port block is base + 10 x N, so ro1 lands on 8110/7310/55442/5110, ro2 on
# 8120/7320/55452/5120, and so on. A run with no selector keeps the base ports
# and the unsuffixed names, which is why its behaviour is unchanged and why it
# can also run beside a selected one. An explicitly exported port or URL still
# wins, for a host that needs a different range.
#
# The supporting objective is the exception: each of its studies owns a stack and
# sets its own project, suffix and ports (8160/7360/55492/5160 for isolation,
# 8170/7370/55502/5170 for deployment), so the runner starts no stack for it.
RO_PORT_OFFSET=0
NAME_SUFFIX=""
if [[ "$SELECTED_RO" == "supporting" ]]; then
  RO_PORT_OFFSET=60
  NAME_SUFFIX="_supporting"
elif [[ -n "$SELECTED_RO" ]]; then
  RO_PORT_OFFSET=$(( ${SELECTED_RO#ro} * 10 ))
  NAME_SUFFIX="_${SELECTED_RO}"
fi
COMPOSE_PROJECT="arrowmapper-validation${SELECTED_RO:+-$SELECTED_RO}"
COMPOSE_ARGS=(-p "$COMPOSE_PROJECT" -f "$COMPOSE_FILE" --profile validation)
# The same project with the RO4 override added: the backend runs four uvicorn
# workers, which is what lets two saves of one document race on the version number.
RO4_OVERRIDE_FILE="$SCRIPT_DIR/docker-compose.validation.ro4-workers.yml"
COMPOSE_ARGS_MULTI=(-p "$COMPOSE_PROJECT" -f "$COMPOSE_FILE" -f "$RO4_OVERRIDE_FILE" --profile validation)

export ARROWMAPPER_VALIDATION_NAME_SUFFIX="$NAME_SUFFIX"
export ARROWMAPPER_VALIDATION_POSTGRES_PORT="${ARROWMAPPER_VALIDATION_POSTGRES_PORT:-$((55432 + RO_PORT_OFFSET))}"
export ARROWMAPPER_VALIDATION_GRAPHDB_PORT="${ARROWMAPPER_VALIDATION_GRAPHDB_PORT:-$((7300 + RO_PORT_OFFSET))}"
export ARROWMAPPER_VALIDATION_BACKEND_PORT="${ARROWMAPPER_VALIDATION_BACKEND_PORT:-$((8100 + RO_PORT_OFFSET))}"
export ARROWMAPPER_VALIDATION_FRONTEND_PORT="${ARROWMAPPER_VALIDATION_FRONTEND_PORT:-$((5100 + RO_PORT_OFFSET))}"
export ARROWMAPPER_VALIDATION_BACKEND_CONTAINER="${ARROWMAPPER_VALIDATION_BACKEND_CONTAINER:-arrow_mapper_validation_test_backend${NAME_SUFFIX}}"

export ARROWMAPPER_VALIDATION_MODE=1
export ARROWMAPPER_VALIDATION_DATABASE_URL="${ARROWMAPPER_VALIDATION_DATABASE_URL:-postgresql://arrow_mapper_test:arrow_mapper_test_pass@localhost:${ARROWMAPPER_VALIDATION_POSTGRES_PORT}/arrow_mapper_validation_test}"
export ARROWMAPPER_VALIDATION_API_URL="${ARROWMAPPER_VALIDATION_API_URL:-http://localhost:${ARROWMAPPER_VALIDATION_BACKEND_PORT}}"
export ARROWMAPPER_VALIDATION_FRONTEND_URL="${ARROWMAPPER_VALIDATION_FRONTEND_URL:-http://localhost:${ARROWMAPPER_VALIDATION_FRONTEND_PORT}}"
export ARROWMAPPER_VALIDATION_GRAPHDB_URL="${ARROWMAPPER_VALIDATION_GRAPHDB_URL:-http://localhost:${ARROWMAPPER_VALIDATION_GRAPHDB_PORT}}"
export ARROWMAPPER_VALIDATION_PCA_RDL_REPOSITORY="${ARROWMAPPER_VALIDATION_PCA_RDL_REPOSITORY:-pca_rdl_validation_test}"

if [[ -n "$SELECTED_RO" ]]; then
  echo "Stack for ${SELECTED_RO^^}: project ${COMPOSE_PROJECT}, API ${ARROWMAPPER_VALIDATION_API_URL}, GraphDB ${ARROWMAPPER_VALIDATION_GRAPHDB_URL}."
fi

# Bootstrapped unconditionally for every actual run (full or any single RO):
# every implemented study's dependencies are pinned in config/tools.yaml
# (Playwright + browser, psycopg2-binary, rdflib, requests, plus the ROBOT/
# HermiT jar) and installed together, regardless of which RO is selected.
if [[ "${ARROWMAPPER_VALIDATION_SKIP_TOOL_BOOTSTRAP:-0}" != "1" ]]; then
  echo "Installing and verifying pinned validation tools..."
  ROBOT_JAR="$($PYTHON "$PACKAGE_DIR/bootstrap_tools.py")"
  export ARROWMAPPER_ROBOT_JAR="$ROBOT_JAR"
else
  export ARROWMAPPER_ROBOT_JAR="${ARROWMAPPER_ROBOT_JAR:-$SCRIPT_DIR/.tools/robot-1.9.10.jar}"
fi
if [[ -z "$SELECTED_RO" || "$SELECTED_RO" == "ro1" ]]; then
  export ARROWMAPPER_RO1_BROWSER="${ARROWMAPPER_RO1_BROWSER:-1}"
  export ARROWMAPPER_RO1_OOPS="${ARROWMAPPER_RO1_OOPS:-1}"
fi

"$PYTHON" -c \
  "from validation.common.test_database import require_test_database; require_test_database()"

# Objectives that run as a pipeline of sequential workers (validation/shard_runner.py). Each is divided by
# seed over as many isolated stacks as the machine can hold (90% of its free cores and Docker memory, never
# more than there are seeds), merged into the usual evidence files when its workers finish, and only then does
# the next objective start. The log of each says when its workers started and when they finished.
# ARROWMAPPER_PARALLEL=0 restores the original behaviour: one shared stack, one study after another.
# ARROWMAPPER_MAX_WORKERS caps the pool and ARROWMAPPER_SEED_INDEXES (for example 0,1,2) runs only those seeds,
# which leaves the evidence pending, as any shortened run does.
SHARDED_FAILED=0
if [[ "${ARROWMAPPER_PARALLEL:-1}" != "0" ]]; then
  for sharded_ro in ro1 ro2 ro3 ro4 ro5; do
    has_studies=false
    for study in "${STUDIES[@]+"${STUDIES[@]}"}"; do
      [[ "$(basename "$study")" =~ ^${sharded_ro}_ ]] && has_studies=true
    done
    [[ "$has_studies" == true ]] || continue
    # A resumed objective (--from a later step) keeps the original order: its earlier steps are not rerun.
    if [[ -n "$FROM_STEP" && "$sharded_ro" == "$RESUME_RO" ]] && (( FROM_INDEX > 1 )); then
      continue
    fi
    echo "Running ${sharded_ro^^} as a pipeline of sequential workers..."
    shard_args=(--ro "$sharded_ro")
    [[ -n "${ARROWMAPPER_SEED_INDEXES:-}" ]] && shard_args+=(--seed-indexes "$ARROWMAPPER_SEED_INDEXES")
    [[ -n "${ARROWMAPPER_MAX_WORKERS:-}" ]] && shard_args+=(--max-workers "$ARROWMAPPER_MAX_WORKERS")
    "$PYTHON" "$PACKAGE_DIR/shard_runner.py" "${shard_args[@]}" || SHARDED_FAILED=1
    remaining=()
    for study in "${STUDIES[@]+"${STUDIES[@]}"}"; do
      [[ "$(basename "$study")" =~ ^${sharded_ro}_ ]] || remaining+=("$study")
    done
    STUDIES=("${remaining[@]+"${remaining[@]}"}")
  done
fi

# Both supporting studies manage a Compose project of their own, so a run made of
# nothing but those must not start the shared stack at all.
NEEDS_STACK=false
for study in "${STUDIES[@]+"${STUDIES[@]}"}"; do
  owns_its_stack "$(basename "$study")" || NEEDS_STACK=true
done

stop_validation_stack() {
  if [[ "${ARROWMAPPER_VALIDATION_KEEP_STACK:-0}" != "1" ]]; then
    docker compose "${COMPOSE_ARGS[@]}" down
  fi
}
trap stop_validation_stack EXIT

if [[ "$NEEDS_STACK" == true ]]; then
  echo "Starting isolated validation stack..."
  docker compose "${COMPOSE_ARGS[@]}" down --volumes --remove-orphans >/dev/null 2>&1 || true
  docker compose "${COMPOSE_ARGS[@]}" up -d --build --wait --wait-timeout 300

  echo "Creating validation companies and users..."
  PYTHONPATH="$SCRIPT_DIR" "$PYTHON" "$PACKAGE_DIR/seed_test_data.py"
fi

# Recreates only the backend, with one uvicorn worker (the deployed configuration)
# or with the RO4 override's four, and records which for the study that follows.
recreate_backend() {
  local mode="$1"
  local -a args=("${COMPOSE_ARGS[@]}")
  local workers=1
  if [[ "$mode" == "multi" ]]; then
    args=("${COMPOSE_ARGS_MULTI[@]}")
    workers=4
  fi
  echo "Restarting the backend with ${workers} uvicorn worker(s)..."
  docker compose "${args[@]}" up -d --no-deps --force-recreate --wait --wait-timeout 300 backend || return 1
  export ARROWMAPPER_RO4_BACKEND_WORKERS="$workers"
}

# One study, two configurations. A failure to reach either leaves that mode's
# partial result absent, which the study reports as an incomplete run rather
# than as a pass.
run_ro4_concurrency() {
  local study="$1" status=0
  recreate_backend single && "$PYTHON" "$study" --mode single || status=1
  recreate_backend multi && "$PYTHON" "$study" --mode multi || status=1
  recreate_backend single || status=1
  return "$status"
}
export ARROWMAPPER_RO4_BACKEND_WORKERS=1
# Installing the seed's template again must add nothing. With blank restrictions every install made
# the store hold one more copy of each, which slowed each reinstall and the drop at the end of the seed.
export ARROWMAPPER_RO4_STABLE_BLANK_NODES=1

# One RO4 unit of work on a stack of its own: bring the stack up, seed it, run the unit's studies
# one after another and remove the stack. Runs in a background job, so every export below stays here.
run_ro4_unit() {
  local index="$1"; shift
  local -a unit_studies=("$@")
  local offset=$((40 + index))
  local suffix="_ro4_s${index}"
  local project="arrowmapper-validation-ro4-s${index}"
  local postgres_port=$((55432 + offset)) graphdb_port=$((7300 + offset))
  local backend_port=$((8100 + offset)) frontend_port=$((5100 + offset))
  export ARROWMAPPER_VALIDATION_NAME_SUFFIX="$suffix"
  export ARROWMAPPER_VALIDATION_POSTGRES_PORT="$postgres_port"
  export ARROWMAPPER_VALIDATION_GRAPHDB_PORT="$graphdb_port"
  export ARROWMAPPER_VALIDATION_BACKEND_PORT="$backend_port"
  export ARROWMAPPER_VALIDATION_FRONTEND_PORT="$frontend_port"
  export ARROWMAPPER_VALIDATION_BACKEND_CONTAINER="arrow_mapper_validation_test_backend${suffix}"
  export ARROWMAPPER_VALIDATION_DATABASE_URL="postgresql://arrow_mapper_test:arrow_mapper_test_pass@localhost:${postgres_port}/arrow_mapper_validation_test"
  export ARROWMAPPER_VALIDATION_API_URL="http://localhost:${backend_port}"
  export ARROWMAPPER_VALIDATION_FRONTEND_URL="http://localhost:${frontend_port}"
  export ARROWMAPPER_VALIDATION_GRAPHDB_URL="http://localhost:${graphdb_port}"
  # The accounts of this stack are not the shared stack's, so they are not written over its record.
  export ARROWMAPPER_VALIDATION_FIXTURE_RECORD="${TMPDIR:-/tmp}/arrowmapper-ro4-s${index}-fixtures.json"
  COMPOSE_ARGS=(-p "$project" -f "$COMPOSE_FILE" --profile validation)
  COMPOSE_ARGS_MULTI=(-p "$project" -f "$COMPOSE_FILE" -f "$RO4_OVERRIDE_FILE" --profile validation)
  local status=0 study name
  echo "[RO4 stack ${index}] starting ${project} on API port ${backend_port}, GraphDB port ${graphdb_port}."
  docker compose "${COMPOSE_ARGS[@]}" down --volumes --remove-orphans >/dev/null 2>&1 || true
  # No RO4 study opens the front end, so only the database, GraphDB and the backend are started.
  if docker compose "${COMPOSE_ARGS[@]}" up -d --build --wait --wait-timeout 300 backend \
     && PYTHONPATH="$SCRIPT_DIR" "$PYTHON" "$PACKAGE_DIR/seed_test_data.py"; then
    for study in "${unit_studies[@]}"; do
      name="$(basename "$study")"
      echo "[RO4 stack ${index}] running ${name}..."
      if [[ "$name" == "ro4_concurrent_save.py" ]]; then
        run_ro4_concurrency "$study" || status=1
      else
        "$PYTHON" "$study" || status=1
      fi
    done
  else
    echo "[RO4 stack ${index}] could not be brought up, so its studies were not run." >&2
    status=1
  fi
  if [[ "${ARROWMAPPER_VALIDATION_KEEP_STACK:-0}" != "1" ]]; then
    docker compose "${COMPOSE_ARGS[@]}" down --volumes --remove-orphans >/dev/null 2>&1 || true
  fi
  return "$status"
}

# Runs the deferred RO4 studies in groups, as many groups at once as the machine allows. The state
# machine and the invariants form one group, because the invariants read what the state machine wrote.
run_ro4_parallel() {
  local -a groups=()
  local state_machine="" invariants="" study name
  for study in "${RO4_STUDIES[@]}"; do
    name="$(basename "$study")"
    case "$name" in
      ro4_state_machine.py) state_machine="$study" ;;
      ro4_invariants.py) invariants="$study" ;;
      *) ;;
    esac
  done
  if [[ -n "$state_machine" ]]; then
    groups+=("$state_machine${invariants:+;$invariants}")
  elif [[ -n "$invariants" ]]; then
    groups+=("$invariants")
  fi
  for study in "${RO4_STUDIES[@]}"; do
    name="$(basename "$study")"
    [[ "$name" == "ro4_state_machine.py" || "$name" == "ro4_invariants.py" ]] || groups+=("$study")
  done
  local slots
  slots="$("$PYTHON" "$PACKAGE_DIR/parallel_slots.py" --units "${#groups[@]}" --explain)"
  echo "Running ${#groups[@]} RO4 group(s), ${slots} at a time, each on a stack of its own."
  local ro4_failed=0 index=0 group
  local -a members
  for group in "${groups[@]}"; do
    while (( $(jobs -rp | wc -l) >= slots )); do
      wait -n || ro4_failed=1
    done
    IFS=';' read -ra members <<< "$group"
    run_ro4_unit "$index" "${members[@]}" &
    index=$((index + 1))
  done
  while (( $(jobs -rp | wc -l) > 0 )); do
    wait -n || ro4_failed=1
  done
  return "$ro4_failed"
}

# A study that measures what the store offers must see only its own uploads, so
# the evaluation's own graphs are dropped when the run moves from one objective
# to the next. The stack itself is wiped only once, before the loop, and the
# pinned reference graphs are never touched.
failed="$SHARDED_FAILED"
current_ro=""
DEFERRED=()
RO4_STUDIES=()
for study in "${STUDIES[@]+"${STUDIES[@]}"}"; do
  name="$(basename "$study")"
  study_ro=""
  [[ "$name" =~ ^(ro[1-5]|supporting)_ ]] && study_ro="${BASH_REMATCH[1]}"
  if owns_its_stack "$name"; then
    if [[ "$name" =~ ^ro4_ ]]; then
      RO4_STUDIES+=("$study")
    else
      DEFERRED+=("$study")
    fi
    continue
  fi
  if [[ -n "$current_ro" && "$study_ro" != "$current_ro" ]]; then
    echo "Clearing ${current_ro^^} uploads from the validation GraphDB..."
    "$PYTHON" "$PACKAGE_DIR/clear_validation_graphs.py" || failed=1
  fi
  current_ro="$study_ro"
  echo "Running $name..."
  if [[ "$name" == "ro4_concurrent_save.py" ]]; then
    run_ro4_concurrency "$study" || failed=1
  else
    "$PYTHON" "$study" || failed=1
  fi
done

# The RO4 studies come after the shared stack's last study, each on a stack of its own; the shared
# stack is removed first so the host is not running more stacks than it has memory for.
if [[ ${#RO4_STUDIES[@]} -gt 0 ]]; then
  if [[ "$NEEDS_STACK" == true ]]; then
    echo "Removing the shared validation stack before the RO4 studies..."
    docker compose "${COMPOSE_ARGS[@]}" down --volumes --remove-orphans || true
    NEEDS_STACK=false
  fi
  run_ro4_parallel || failed=1
fi

# Last, because each of these studies brings up a stack of its own: the shared
# stack is removed first so the host is not running two or three stacks at once,
# and each study then creates and removes its own Compose project, on its own
# ports, so nothing it does can reach the ordinary application.
if [[ ${#DEFERRED[@]} -gt 0 ]]; then
  if [[ "$NEEDS_STACK" == true ]]; then
    echo "Removing the shared validation stack before the supporting studies..."
    docker compose "${COMPOSE_ARGS[@]}" down --volumes --remove-orphans || true
  fi
  for study in "${DEFERRED[@]}"; do
    echo "Running $(basename "$study") in a stack of its own..."
    "$PYTHON" "$study" || failed=1
  done
fi

echo "Recomputing claim verdicts from the fresh evidence..."
"$PYTHON" "$PACKAGE_DIR/claim_traceability.py" || failed=1
echo "Validating evidence and writing the final manifest..."
"$PYTHON" "$PACKAGE_DIR/finalize_outputs.py" || failed=1
# The matrix is generated last, over the frozen evidence, so the verdicts and
# checksums it records are the ones that evidence supports. A matrix generated
# mid-run records a state that no longer exists.
echo "Generating the claim traceability matrix over the frozen evidence..."
"$PYTHON" "$PACKAGE_DIR/claim_traceability.py" "${TRACEABILITY_ARGS[@]+"${TRACEABILITY_ARGS[@]}"}" || failed=1
exit "$failed"
