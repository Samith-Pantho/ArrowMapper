# ArrowMapper validation package

This package holds the pre-registered, reproducible evaluations used as reproducible evaluation evidence. It is separate from production code and does not replace the older scripts in `Evaluation/`.

The files under `config/` are JSON-compatible YAML so the foundation commands require only the Python standard library. RO-specific ontology studies may additionally require `rdflib`, reasoners, SHACL tooling, Hypothesis, Playwright, PostgreSQL, and the running application stack.

Run the Phase 2 foundation checks from the repository root:

```bash
bash Evaluation/run_validations.sh --foundation-only
```

This command verifies all pinned input hashes and regenerates the claim traceability report under `outputs/supporting/`. Pending verdicts and missing evidence are expected until the RO-specific studies are implemented and run. Use `claim_traceability.py --strict` only for the final evidence package.

Run every implemented RO evaluation with `bash Evaluation/run_validations.sh`, or pass one case-insensitive RO selector to run only that objective inside a fresh isolated stack, for example `bash Evaluation/run_validations.sh RO1`. Valid selectors are `RO1` through `RO5`. A selected RO is resolved before Docker starts; when no scripts exist for it, the runner exits with an error without changing evidence or starting the stack. A valid selected run clears only that RO's previous generated evidence under `outputs/roN/` while preserving `.gitkeep`, regenerates traceability without stale results, starts the validation stack, creates the deterministic companies and users, runs only the matching scripts, regenerates traceability again, and shuts the stack down. An all-RO run does not perform this per-RO cleanup.

Database-backed studies run only against the isolated stack in `Evaluation/docker-compose.validation.yml`. The stack contains `test-db`, a separate GraphDB, a test backend, and a test frontend on ports 55432, 7300, 8100, and 5100.

A run with an RO selector gets a stack of its own, so objectives can run at the same time. The Compose project becomes `arrowmapper-validation-roN`; the containers, volumes and network all carry the objective's suffix, for example `arrow_mapper_validation_test_backend_ro1`, `arrow_mapper_validation_test_graphdb_data_ro1` and `arrow_mapper_validation_test_network_ro1`; and the host ports are offset by ten times the objective number, so RO1 serves its API on 8110 and RO2 on 8120. Only the published host port differs between stacks: each container keeps its ordinary internal port on its own network, so the backend still reaches `test-db:5432` and `test-graphdb:7200` whichever objective it belongs to. `run_validations.sh RO1 --strict --rerun` and `run_validations.sh RO2 --strict --rerun` therefore share nothing: separate containers, separate volumes, separate ports, and separate `outputs/roN/` evidence. A run without a selector keeps the base ports and unsuffixed names, so it is unchanged and can run beside a selected one. Exporting any of `ARROWMAPPER_VALIDATION_BACKEND_PORT`, `..._GRAPHDB_PORT`, `..._POSTGRES_PORT`, or `..._FRONTEND_PORT` overrides the computed value for a host that needs a different range. Each parallel stack runs its own GraphDB with a 4 GB default heap, so check the Docker host has memory for every stack before starting several. The ordinary ArrowMapper database and GraphDB are not used. Before a full run, the runner removes only the `arrowmapper-validation` test volumes so previous custom graphs and rows cannot contaminate the evidence. It then starts the stack and stops it after the run; set `ARROWMAPPER_VALIDATION_KEEP_STACK=1` only while debugging.

After the isolated backend becomes healthy and before an RO study starts, the runner executes `seed_test_data.py`. Following the API-based pattern in `Evaluation/Testing/seed_test_data.py`, it reuses or creates Company A through Company E, signs up one standard user and one administrator for each company, and promotes the administrator accounts through the system-admin API. The deterministic account catalogue is in `config/test_fixtures.yaml`. Company A/B retain the legacy `a@a.com` and `b@b.com` users used by earlier evaluation scripts. Fixture setup is idempotent and refuses non-loopback API targets or database names without the `_test` suffix. A password-free record of the resolved company and user IDs is written to `outputs/supporting/test_fixtures.json` for the study scripts and reproducibility archive.

New evaluation code must obtain its database target through `common.test_database.require_test_database()`. This requires `ARROWMAPPER_VALIDATION_MODE=1`, reads only `ARROWMAPPER_VALIDATION_DATABASE_URL`, and rejects any database name that does not end in `_test`. After connecting, call `assert_connected_test_database()` before creating or deleting fixtures.

The traceability chain is:

```text
RQ clause -> RO -> requirement -> application component
-> evaluation -> independent oracle -> evidence file -> verdict
```

Do not edit generated evidence to make a criterion pass. Update the implementation or preregistration transparently, retain failed observations, and report deviations from the registered design.

## Phase 4: RO1 ontology builder validation

The RO1 implementation is evaluation-only. It calls the existing administrator UI/API, preserves every downloaded production Turtle module, derives expected RDF independently from the registered selections, loads outputs only into the isolated validation GraphDB, and records bounded verdicts. It does not import or modify the production ontology generator.

The runner executes RO1 in dependency order:

1. `ro1_builder_workflow.py` creates the 2,340 registered class/seed outputs, downloads them, measures selection-to-axiom fidelity, and records the empty-selection, no-filler, duplicate-filler, quality-only, activity-only, and Unicode-label controls separately.
2. `ro1_competency_questions.py` applies the five encoding competency questions.
3. `ro1_all_class_roundtrip.py` checks GraphDB/API round trips, direct-SPARQL/API agreement over the OWL 2 RL closure, registered-selection recall, graph containment, replacement, unrelated-class stability, and core fingerprints. It refuses a validation repository that already contains custom graphs.
4. `ro1_external_tool_checks.py` runs the sampled ROBOT/HermiT workflow and copied mutations, with optional OOPS! scanning.
5. `ro1_conformance_reasoning.py` combines exhaustive structural results with sampled reasoning evidence.
6. `ro1_semantics.py` writes the formal OWL/application-interpretation table.

For a development smoke run, start the isolated stack, seed it, and pass a small `--limit` directly to the builder, competency-question, round-trip, or conformance script. Limited runs receive a `pending` verdict and cannot be used as final evidence.

The full runner bootstraps the pinned ROBOT/HermiT jar, Python packages, and Playwright Chromium declared in `config/tools.yaml`; it verifies the ROBOT checksum and launches the browser once before starting the study. It enables both the browser smoke and the approved synthetic-module OOPS! submission. Set `ARROWMAPPER_RO1_OOPS=0` to suppress that third-party submission for an offline development run. Set `ARROWMAPPER_VALIDATION_SKIP_TOOL_BOOTSTRAP=1` only when the same tools have already been provisioned and `ARROWMAPPER_ROBOT_JAR` or `ARROWMAPPER_ROBOT_COMMAND` identifies ROBOT. Missing or timed-out external tools are recorded as `incomplete`, never as successful checks.

## Phase 5: RO2 guided-selection validation

The implemented RO2 correctness tier is evaluation-only. `ro2_selection_correctness.py` generates and loads one complete 234-class registered template for each of the ten RO2 seeds, then compares every live `class-mappings` response with an independent source-file/OWL 2 RL expectation. Each complete seed template is installed in bounded 20-class transactions so GraphDB can materialise OWL 2 RL entailments within the backend's normal request timeout; all batches are present before any class is measured. The batch size is recorded in the evidence and can be overridden with `ARROWMAPPER_RO2_TEMPLATE_BATCH_SIZE` for diagnosis. This is the production endpoint `OntologySection.jsx` calls when a class is selected, so the study observes the exact quality and activity rows exposed by the guided editor after the administrator-defined template has been stored. It reports the guided decision-set size per class and seed beside the unguided 144-quality/42-activity catalogue. `ro2_unit_entailment.py` compares direct PCA unit assertions, independently entailed `rdfs:seeAlso` values, and the live API for every quality covered by the registered templates. It also creates a separate `empty`-ruleset validation repository and records the expected disappearance of subproperty-dependent unit relations. Both files use the registered umbrella study identifier `E-RO2`; the evidence filename distinguishes the sub-study.

For a smoke run after starting and seeding the isolated stack, use `--class-limit` and `--seed-limit` on the selection and walkthrough scripts, or `--class-limit` on the unit script. Limited runs remain `pending`. The walkthrough writes `ro2/walkthrough_runs.csv`; the KLM stage writes `ro2/klm_model.csv` and the machine-readable `ro2/cost_summary.json` used for claim traceability. The registered comparator decision is “No comparator modelled.”

GraphDB receives a 4 GB maximum Java heap by default because the exhaustive round trip repeatedly evaluates distinct bindings over the reasoned repository. Override it with `ARROWMAPPER_VALIDATION_GRAPHDB_MAX_HEAP` if the Docker host requires a different allocation. The API client renews the validation administrator token shortly before expiry and retries one unexpected HTTP 401 response after logging in again.

The principal evidence files are written under `outputs/ro1/`. Generated modules and tool outputs are retained below `outputs/ro1/artifacts/` and are never substituted for application output.
