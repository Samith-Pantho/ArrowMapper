# ArrowMapper validation package

This package holds the pre-registered, reproducible evaluations used as reproducible evaluation evidence. It is separate from production code and does not replace the older scripts in `Evaluation/`.

The files under `config/` are JSON-compatible YAML so the foundation commands require only the Python standard library. RO-specific ontology studies may additionally require `rdflib`, reasoners, SHACL tooling, Hypothesis, Playwright, PostgreSQL, and the running application stack.

Run the foundation checks from the repository root:

```bash
bash Evaluation/run_validations.sh --foundation-only
```

This command verifies all pinned input hashes and regenerates the claim traceability report under `outputs/supporting/`. Pending verdicts and missing evidence are expected until the RO-specific studies are implemented and run. Use `claim_traceability.py --strict` only for the final evidence package.

Run every implemented RO evaluation with `bash Evaluation/run_validations.sh`, or pass one case-insensitive RO selector to run only that objective inside a fresh isolated stack, for example `bash Evaluation/run_validations.sh RO1`. Valid selectors are `RO1` through `RO5`, `SUPPORTING`, and `SUPPORTING-ISOLATION` or `SUPPORTING-DEPLOY` for one supporting study on its own. The supporting studies start stacks of their own, so the runner starts no shared stack for them (see §9). A selected RO is resolved before Docker starts; when no scripts exist for it, the runner exits with an error without changing evidence or starting the stack. A valid selected run clears only that RO's previous generated evidence under `outputs/roN/` while preserving `.gitkeep`, regenerates traceability without stale results, starts the validation stack, creates the deterministic companies and users, runs only the matching scripts, regenerates traceability again, and shuts the stack down. An all-RO run does not perform this per-RO cleanup.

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

## 4: RO1 ontology builder validation

RO1 asks whether the ontology builder turns an administrator's selections into a correct OWL module. It is evaluation-only: it calls the existing administrator UI and API, preserves every downloaded production Turtle module, derives the expected RDF independently from the registered selections, loads outputs only into the isolated validation GraphDB, and records bounded verdicts. It does not import or modify the production ontology generator. `planning/ArrowMapper_RO1_Evaluation_Logic.md` explains the design in plain language.

**Studies.** The runner executes them in the order declared by `RO1_ORDER`:

1. `ro1_builder_workflow.py` creates the 2,340 registered class/seed outputs, downloads them, measures selection-to-axiom fidelity, and records the empty-selection, no-filler, duplicate-filler, quality-only, activity-only, and Unicode-label controls separately.
2. `ro1_competency_questions.py` applies the five encoding competency questions.
3. `ro1_all_class_roundtrip.py` checks GraphDB/API round trips, direct-SPARQL/API agreement over the OWL 2 RL closure, registered-selection recall, graph containment, replacement, unrelated-class stability, and core fingerprints. It refuses a validation repository that already contains custom graphs.
4. `ro1_external_tool_checks.py` runs the sampled ROBOT/HermiT workflow and copied mutations, with optional OOPS! scanning.
5. `ro1_template_oracle.py` compares every one of the 2,340 outputs with an independent expansion made by `robot template`, using one JVM launch per registered seed.
6. `ro1_conformance_reasoning.py` combines exhaustive structural results with sampled reasoning evidence.
7. `ro1_semantics.py` writes the formal OWL/application-interpretation table.

**Evidence.** The principal files are written under `outputs/ro1/`. Generated modules and tool outputs are retained below `outputs/ro1/artifacts/` and are never substituted for application output.

**Run.** `bash Evaluation/run_validations.sh RO1 --strict --rerun`; `--from STEP` resumes by script name or by number. For a development smoke run, start the isolated stack, seed it, and pass a small `--limit` (or `--seed-limit`) directly to the builder, competency-question, round-trip, or conformance script. Limited runs receive a `pending` verdict and cannot be used as final evidence.

**Tools and settings.**

- The full runner bootstraps the pinned ROBOT/HermiT jar, Python packages, and Playwright Chromium declared in `config/tools.yaml`; it verifies the ROBOT checksum and launches the browser once before starting the study.
- It enables both the browser smoke and the approved synthetic-module OOPS! submission. Set `ARROWMAPPER_RO1_OOPS=0` to suppress that third-party submission for an offline development run.
- Set `ARROWMAPPER_VALIDATION_SKIP_TOOL_BOOTSTRAP=1` only when the same tools have already been provisioned and `ARROWMAPPER_ROBOT_JAR` or `ARROWMAPPER_ROBOT_COMMAND` identifies ROBOT. Missing or timed-out external tools are recorded as `incomplete`, never as successful checks.
- GraphDB receives a 4 GB maximum Java heap by default because the exhaustive round trip repeatedly evaluates distinct bindings over the reasoned repository. Override it with `ARROWMAPPER_VALIDATION_GRAPHDB_MAX_HEAP` if the Docker host requires a different allocation.
- The API client renews the validation administrator token shortly before expiry and retries one unexpected HTTP 401 response after logging in again.

## 5: RO2 guided-selection validation

RO2 asks whether the guided editor offers the right quality and activity rows when an administrator selects a class, and whether that guidance saves effort. The correctness studies are evaluation-only.

**Studies.** The runner executes them in the order declared by `RO2_ORDER`:

1. `ro2_selection_correctness.py` generates and loads one complete 234-class registered template for each of the ten RO2 seeds, then compares every live `class-mappings` response with an independent source-file/OWL 2 RL expectation. This is the production endpoint `OntologySection.jsx` calls when a class is selected, so the study observes the exact quality and activity rows the guided editor exposes after the administrator-defined template has been stored. It reports the guided decision-set size per class and seed beside the unguided 144-quality/42-activity catalogue. Each complete seed template is installed in bounded 20-class transactions so GraphDB can materialise OWL 2 RL entailments within the backend's normal request timeout; all batches are present before any class is measured. The batch size is recorded in the evidence and can be overridden with `ARROWMAPPER_RO2_TEMPLATE_BATCH_SIZE` for diagnosis.
2. `ro2_unit_entailment.py` compares direct PCA unit assertions, independently entailed `rdfs:seeAlso` values, and the live API for every quality covered by the registered templates. It also creates a separate `empty`-ruleset validation repository and records the expected disappearance of subproperty-dependent unit relations.
3. `ro2_walkthrough_repeated.py` runs the registered task through the deployed guided editor in the browser and writes `walkthrough_runs.csv`.
4. `ro2_klm_model.py` applies the preregistered KLM model to the browser traces and writes `klm_model.csv` and the machine-readable `cost_summary.json` used for claim traceability. The registered comparator decision is "No comparator modelled."

Both correctness files use the registered umbrella study identifier `E-RO2`; the evidence filename distinguishes the sub-study.

**Evidence.** `outputs/ro2/`.

**Run.** `bash Evaluation/run_validations.sh RO2 --strict --rerun`. For a smoke run after starting and seeding the isolated stack, use `--class-limit` and `--seed-limit` on the selection and walkthrough scripts, or `--class-limit` on the unit script. Limited runs remain `pending`.

## 6: RO3 validation effectiveness

RO3 asks whether the four validation layers (completeness, IRI syntax, term existence, class-property applicability) catch mistakes and report them with the right severity, row and field. It is evaluation-only: it calls `POST /api/v1/validation/validate` as the Company A standard user, installs its fixtures through the existing admin endpoints, and reads the isolated GraphDB only as an oracle input. `planning/ArrowMapper_RO3_Evaluation_Logic.md` explains the whole design in plain language.

**What each layer reads.** Layers 1 (completeness) and 2 (IRI syntax) read the company's own fields, including `internalUri`. Layers 3 (term existence) and 4 (class-property applicability) read PCA URIs only: the section class, the quality `pcaUri` and `uom`, and the activity `pcaUri`. They never look up or license a company address, because the PCA reference repository does not hold company terms. A class is licensed for a filler when a `someValuesFrom` restriction on the class or a named superclass declares that filler, or declares a narrower one and some restriction in the installed graph names the filler. A broader filler that no restriction names is not licensed, and a narrower one never is. The oracle reads this from the condition graph before the first request is sent.

**Installed-template setups.** The study runs under five conditions, C0 to C4. The conditions are defined on PCA terms: C0 installs no template module (every PCA term exists and none is licensed for any class), C1 the complete template the application generated (every selected pair licensed), C2 the same module with its restrictions removed (declared, unlicensed), C3 a seeded half of the restrictions, and C4 every restriction moved to the wrong class, the wrong property, or both. The expected report for a document therefore changes with the condition, and the oracle works it out from the installed graph.

**Studies.** The runner executes them in the order declared by `RO3_ORDER`, so `--from STEP` can resume at a later one (by name or by number, as for RO1 and RO2) when the files it reads are still on disk:

1. `ro3_validation_effectiveness.py` is the main study. For each of the ten RO3 seeds and each of the five conditions it installs the seed's template and the condition's company graph as one named graph, builds the documents from `config/ro3_fault_catalogue.yaml`, works out the expected `(layer, section, row, field, severity)` tuples with the independent oracle, writes those answer keys to `outputs/ro3/artifacts/manifests/<seed>-<condition>.json` with their SHA-256 **before the first request**, and then sends every document. Per condition it sends 4,277 requests: 2,340 clean documents, 660 single faults (the 19 registered fault operators, ten cases per cell, one per seed), 807 layer combinations (generated once, under the first seed), 130 pairwise shape rows, 230 positive controls, 60 blind spots (including the two that put an absent or other-class company address in a row and expect silence from layers 3 and 4), 40 boundary controls and 10 mixed-address controls. That is 21,385 requests over C0 to C4, plus one store-down control. It also runs the empty-graph control: the answers are compared with those of an oracle that knows no ontology, and that comparison must fail for clean and for faulty documents. It refuses to start when the catalogue no longer matches its registered hash or when the store already holds evaluation graphs. Its `metrics.json` carries this study's own verdict, and the claims combine it with the later studies' evidence through `claim_traceability.py`. Progress is printed every 500 requests, for example `RO3 validation effectiveness: 500/21385: 180 warnings in completeness, 86 errors in IRI syntax, 1230 errors in term existence, 1230 warnings in class-property applicability`.
2. `ro3_metamorphic_relations.py` sends 100 documents spread over seeds, conditions, operators and shapes and checks four relations: the same answer twice, reordered sections, an added clean section, and the removed faulty row. It installs each condition graph in the same bounded batches as the main study (`ARROWMAPPER_RO3_CONDITION_BATCH_SIZE`), because one request carrying a whole graph can outlast the backend's request budget. A determinism difference stops the run before the later studies read an unsteady application.
3. `ro3_layer_ablation.py` takes the stored answers and removes one layer at a time for each condition (4 x 5 experiments), counting detection lost, severity lowered, decisions changed and the overlap between layers. It writes `layer_ablation.json`, which is `supported` when all 20 layer-condition experiments ran and the blind spots were reported.
4. `ro3_shacl_differential.py` renders each sampled document as RDF and checks it with SHACL shapes generated from the catalogue into `outputs/ro3/artifacts/shapes.ttl` on each run, executed by the pinned pySHACL 0.25.0 (installed with `--no-deps` only after its wheel's SHA-256 is verified). Agreement is independent for layers 1 and 2; for layers 3 and 4 it checks the constraint logic over facts read from the graphs by SPARQL, and `shacl_agreement.csv` carries that caveat on every row. Planted-fault controls run first. Each disagreement among the oracle, the application and SHACL is triaged as a production defect, a SHACL encoding difference, an oracle defect or an open policy question, and the first twenty are reduced to a smallest document. It writes `shacl_differential.json`: `not_supported` when SHACL could not run or an application result differs from two agreeing opinions, `partially_supported` while a disagreement is open, unclassified or without a third verdict, `supported` otherwise.
5. `ro3_iri_differential.py` compares the oracle's RFC 3987 recogniser, the application and the SHACL pattern on at least 10,000 strings for each of four input levels (random characters, glued pieces, a weighted grammar, and the real addresses of the clean documents), with nearby strings added after every tenth one. The empty string and a lone `-` are registered policy exemptions and are counted separately.

**Verdicts.** There is no separate verdict step. As for RO1 and RO2, each claim takes the weakest verdict among its evidence files, computed by `claim_traceability.py` at the end of the run and written to `claims.yaml`: `C-RQ-VALIDATE` from `metrics.json`, `shacl_differential.json`, `iri_differential.json` and `metamorphic.json`; `C-RQ-SEVERITY` from `metrics.json` (its per-claim entry); `C-RO3-LAYERS` from `layer_ablation.json`. A study that has not run leaves its claims `pending`.

**Registered inputs.** `config/ro3_fault_catalogue.yaml` holds every transformation rule, the required-field table, the IRI generation grammar, every positive-control, blind-spot and boundary input, the tier B constraints, the level-three IRI grammar and the expected behaviours of the boundary controls. Its SHA-256 is recorded in `preregistration.yaml`, and the study refuses to start if the file differs. `common/ro3_model_check.py` enumerates the valid tier B combinations independently of the generator.

**Parallel requests.** Effectiveness uses five deterministic class shards for every seed: 47, 47, 47, 47 and 46 of the 234 classes. Once the parent has installed and frozen a seed/condition graph, five independently authenticated sessions submit those shards concurrently. Progress remains global and is prefixed by the completing shard (`[1]` through `[5]`); completed rows are merged back into registered schedule order before evidence is written. Atomic JSON, CSV and checksum replacement retries transient file-lock errors five times by default; set `ARROWMAPPER_EVIDENCE_WRITE_RETRIES` to a non-negative integer to change the count.

**Failures and retries.** An observed failure outranks an incomplete run. A request that fails is not retried and is counted as a server error. Signing in, GraphDB queries and removals, and uploads are retried where repeating them is harmless (`ARROWMAPPER_VALIDATION_LOGIN_RETRIES`, `ARROWMAPPER_VALIDATION_GRAPHDB_RETRIES`, `ARROWMAPPER_VALIDATION_LOAD_RETRIES`), and a graph removal may take up to `ARROWMAPPER_VALIDATION_DROP_TIMEOUT` seconds (900 by default) because the reasoner has to retract what the graph produced.

**Evidence.** `outputs/ro3/` (`observations.csv`, `coverage_matrix.csv`, `ablation.csv`, `shacl_agreement.csv`, `metrics.json` and the artifacts below it).

**Run.** The registered command is `bash Evaluation/run_validations.sh RO3 --strict --rerun`, with 10 cases per single-fault cell (one per seed) and 10,000 IRI strings per level. For harness development only, `ARROWMAPPER_RO3_CASES_PER_CELL` and `ARROWMAPPER_RO3_IRI_CASES_PER_LEVEL` may shorten the run, and `ARROWMAPPER_RO3_CONDITION_BATCH_SIZE` sets the size of each condition-graph load; shortened evidence remains `pending` and is not citable as the registered study.

## 7: RO4 versioning, audit and save-gate validation

RO4 asks whether saving, versioning, auditing and the save gate stay correct over long sequences of operations. It is evaluation-only: it drives the public document API as the Company A standard user (a Company B user supplies the isolation probes, an administrator the audit cross-check) and reads PostgreSQL directly and read-only. Nothing in `backend/` or `frontend-react/` changes.

**Studies.** The runner executes them in the order declared by `RO4_ORDER`, and each reads what the earlier ones wrote:

1. `ro4_state_machine.py` runs a command-sequence property test: 1,000 generated operations per registered seed over ten seeds (10,000 transitions). Operations and their weights and floors are registered in `config/ro4_operations.yaml`, and each seed's sequence is built by construction (never filtered) from payload pools made by the RO3 generator against a seed-specific C1 store fixture. Every payload is sent once to the validation route before the sequence runs, and a payload the oracle and the route disagree on is dropped and counted as a generator fault, never as an application result. A model of the expected state is kept beside the system and never read from it. After every operation the direct database reader takes a snapshot of the affected document and the fourteen invariants (`config/ro4_invariants.yaml`) are evaluated. Each seed uses 12 PCA RDL classes taken at a fixed stride of 5 from its registered cases, not the 234-class population of RO1 to RO3, so the sequence study trades class breadth for sequence length. Every tenth step the audit list endpoint is also called as the administrator, as the owner and as the Company B user, and the rows each sees are compared with the rows the table holds; the Company B user must see none (invariant 7), and the rows a standard user cannot see because their `user_id` is NULL are counted separately as the audit blind spot. A floor is waived only when its operation needs a worker configuration or store control the run lacks (`multi_worker`, `graphdb_control`); the waiver is recorded as "not applicable" and named in the limitations, never counted as met. A failing sequence is reduced by re-execution, and the reduced sequence is stored. Three metamorphic relations and a wrong-tenant read on every version endpoint close each seed. Per-step snapshots are written to `outputs/ro4/artifacts/steps/<seed>.jsonl.gz`; they are not version-controlled, and each file's SHA-256 is in `state_machine_runs.json`.
2. `ro4_invariants.py` replays every recorded step offline, re-evaluates all fourteen invariants and writes `invariants.csv` (per seed and invariant: steps checked, violations, the first violating step, the registered-manifest hash). Invariants 10 and 12 to 14 describe a state of one document, so their `observed` column is the number of new events (the increase of that state between two snapshots), not the state summed over steps. It also records the checker controls: a wrong model and a wrong database must each produce a violation on every sampled step, and an empty document must leave every invariant satisfied and unchecked. The wrong model also claims the unvalidated first version passed and expects an extra success and error audit row, so it is visible to invariants 9 and 13 on every sampled step; `control_sensitivity` rows record which invariants fired.
3. `ro4_validation_gate.py` exercises the five decision classes of `config/ro4_decision_table.yaml` (pass, warning, error, incomplete, unavailable mid-sequence), at least 100 attempts each over the ten seeds, plus four controls: a forged verdict, a malformed payload (400, no audit row), an empty section list and a legacy-shaped payload (both registered consequences of the gate reading different keys than persistence, each judged on the version its own attempt committed). The save that must succeed after each store restart is recorded as `post_outage_recovery_control`: outside the confusion matrix, but every one must succeed.
4. `ro4_transaction_failure.py` injects the duplicate-URI rollback trigger (at least 100 per seed), an over-long unit as a confirmatory case, and a bounded crash probe that kills the backend 40 to 400 milliseconds into a save, twice per seed. The window between the version commit and the audit write is far narrower than that, so the probe usually reports "no version committed"; that is the probe's resolution and not evidence about the ordering, and it does not refute fact 8.
5. `ro4_concurrent_save.py` runs concurrent saves of one document under one backend worker and under four. The runner restarts the backend with `docker-compose.validation.ro4-workers.yml` between the two passes and restores the deployed configuration afterwards. Run it by hand with `--mode single` and `--mode multi` and the matching `ARROWMAPPER_RO4_BACKEND_WORKERS`; a run that reached only one configuration is reported as incomplete.

**Verdicts.** There is no separate verdict step. Each study writes its own verdict into its own evidence file (`state_machine_runs.json`, `invariant_checks.json`, `validation_gate.json`, `transaction_failures.json`, `concurrent_saves.json`), and `claim_traceability.py`, which the runner calls after the studies, rewrites `config/claims.yaml` from them: a claim takes the weakest verdict among its evidence files, a file that gives per-claim verdicts (`metrics.claim_verdicts`) is read only for the claims it names, and a claim whose evidence is not all present is pending. `invariant_checks.json` carries the invariant table's verdict for each claim it speaks about: a checker-control miss, or a live evaluation that disagrees with its offline replay, leaves `C-RQ-VERSION-AUDIT` pending rather than failed, because neither is an application result, while an observed violation of a claim invariant makes it not supported.

**Concurrency reporting.** The registered expectation (a conflicting save returns 500) is reported per batch: a batch whose two saves did not overlap is `serialised`, and a multi-worker run with any serialised batch is `partially_supported`.

**Evidence.** `outputs/ro4/`.

**Template reinstall.** The state machine's `replace_template` step sends the installed template graph to GraphDB again. Each request waits at most `ARROWMAPPER_RO4_REINSTALL_TIMEOUT` seconds (180 by default) and a timeout or dropped connection is retried, because re-sending triples already present changes nothing. Each reinstall is logged when it starts and when it ends. The state machine clears its documents even when it stops early, so the later RO4 studies still start from an empty store.

**Logs and liveness.** Every study, RO1 to RO5 and supporting, logs lines in one format, `time | RO | study | details` (time is Helsinki local time with its UTC offset, +03:00 in summer and +02:00 in winter; for example `2026-10-06T17:09:57+03:00 | RO3 | ro3_layer_ablation | stage writing_evidence`), whenever it changes stage and at least once a minute while it works (seed, step, violations, an estimate of the time left). The RO column is read from the study's name, and anything a study prints while it runs becomes a line in the same format. RO4 also logs each container stop, kill, restart and health wait. The lines go to the console and to `validation/logs/<ro>/<study>.log` (`logs/ro4/`, `logs/ro5/`, `logs/supporting/`, and so on). A background thread also rewrites `validation/logs/<ro>/<study>.status.json` every 15 seconds with the process id, state, stage, progress and last message, even while the study is blocked inside a container restart. From `Evaluation/`, `python -m validation.common.ro4_log` (or `--watch`, or `--ro 3` for one objective's studies only) reports each study as `RUNNING`, `STALLED` (a live process whose heartbeat stopped), `DEAD` (the process is gone and left no final state), `FINISHED` or `FAILED`. The two concurrency passes keep separate files (`ro4_concurrent_save_single`, `ro4_concurrent_save_multi`). The logs are not evidence, sit outside `outputs/` and are ignored by version control.

**Run.** `bash Evaluation/run_validations.sh RO4 --strict --rerun`. `--steps`, `--attempts`, `--injections` and `--batches` shorten a smoke run; a shortened run is `pending`. RO4 refuses to start on a database that already holds documents.

## 8: RO5 comparison and privacy-preserving exchange

RO5 asks whether two to five companies' mappings of the same PCA RDL class are aligned by PCA URI so that a property one company has mapped and another has not stays visible, and whether the shared JSON export discloses only what its contract declares. It is a black-box evaluation: it calls the existing comparison, document, export and authentication endpoints as the five fixture companies' standard users and changes nothing in `backend/` or `frontend-react/`. `planning/ArrowMapper_RO5_Evaluation_Logic.md` explains the design in plain language.

**Studies.** The runner executes them in the order declared by `RO5_ORDER`:

1. `ro5_comparison_metamorphic.py` builds the fixture and runs the comparison. For each of the ten RO5 seeds it installs that seed's template (RO3's condition C1, so a clean document validates to `pass`) and, for each of the four overlap levels (0, 0.25, 0.5, 1), has each of the five companies save one document that holds all 234 classes and then one follow-up version. A scenario is one class, two to five companies and one overlap level, which gives 37,440 in all, and each is evaluated on two surfaces: S1, the three comparison data endpoints joined by this evaluation's own code, and S2, the server's CSV export read back by its own parser. The expected table comes from the generator's plan and never from the application. It runs the eight comparison relations (company order, content order, identity, addition, internal renaming, union, projection and class additivity) and determinism, the differential check between S1 and S2, the thirteen edge cases of plan section 10.8, and a sensitivity run that injects ten seeded faults into the S1 reference comparator to show which relations can detect what. It writes `comparison_metamorphic.json`, `observations.csv` and the saved fixture records under `artifacts/fixtures/`.
2. `ro5_export_contract.py` exports every saved version through `GET /api/v1/documents/{id}/export`, checks each response against `config/ro5_export_contract.yaml` (required paths present with the saved value, no path outside the contract, custom blocks only on custom rows) and runs the six export relations. It keeps the raw responses, an index and an oracle file under `artifacts/exports/`, writes `export_contract.json`, and clears the documents it read, because it is the last study that needs the application.
3. `ro5_export_privacy.py` searches every kept export for the canary values the generator planted. A PCA-linked row's internal name, URI and unit must appear nowhere, a custom row's name and URI must appear exactly once inside its own block, the author's name must appear once in `Metadata.created_by`, and nothing belonging to another company may appear. Two detector controls run first. It writes `export_privacy.json`.
4. `ro5_independent_consumer.py` runs a consumer in a separate process that imports nothing from the project, reads only the export bytes and the contract, and answers five questions per export; its answers are compared with the oracle. It writes `independent_consumer.json`.

There is no separate verdict step. Each study writes its own verdict into its evidence file, and `claim_traceability.py` gives each claim the weakest verdict of its evidence files and writes it into `config/claims.yaml`, as for RO1 to RO3: `C-RQ-COMPARE` rests on `comparison_metamorphic.json`, `C-RO5-EXPORT` on `export_contract.json` and `independent_consumer.json`, and `C-RO5-PRIVACY` on `export_privacy.json`. The privacy study reads the EX6 count recorded in `export_contract.json` and decides its own verdict: a custom-row block that did not change to the new values makes the claim `partially_supported`, and a missing contract file leaves it `pending`.

**What the export discloses.** The privacy claim is selective disclosure, not anonymity, and it attaches to the JSON export only. A custom row is exported under the company's own name and URI because there is no PCA identifier to carry instead, and `Metadata.created_by` carries the author's name or email address; both are declared in the contract. The comparison screen shows peer companies' internal names and URIs by design, and any standard user can read them for any version.

**Scale and settings.**
- A run saves 200 base and 200 follow-up versions of 234-section documents, so a save can take long; `ARROWMAPPER_RO5_SAVE_TIMEOUT` (900 seconds by default) bounds it, and `ARROWMAPPER_RO3_CONDITION_BATCH_SIZE` sets the size of each template load.
- Request volume: the S2 comparison exports are sent for 26 classes per request (`sampling.s2_classes_per_request`), about 5,500 exports in all. MR8 and MR9 send their own requests, and MR9 sends each company selection's sampled classes twice as one request each. The S1 data endpoints take one version and one class per request, about 54,000 in all, and the JSON export study makes about 1,600. `metrics.requests` in `comparison_metamorphic.json` records the counts actually sent.
- `--seed-limit`, `--overlap-limit`, `--class-limit` and `--follow-up-per-stratum` shorten the comparison study for a smoke run; a shortened run stays `pending`, and the export studies read whatever fixtures it saved.
- The relation registry, the seeded faults, the edge-case expectations and the sampling are in `config/ro5_relations.yaml`, and the export contract in `config/ro5_export_contract.yaml`. Both are listed as inputs of `E-RO5` in `preregistration.yaml`. Only the inputs that never change during development (the ontology files, their manifest and the pinned tool versions) carry a SHA-256, and `verify_inputs.py` checks those at the start of every run.
- Not every relation runs on every scenario. MR1, MR6 and MR7 run on all 37,440; MR8 runs on six adjacent class pairs per seed in the three-company scenarios (240 pairs, `sampling.class_additivity_*`), MR9 on every fifth class, and MR2 to MR5, EX1, EX5 and EX6 on twelve classes per stratum, company and overlap (7,200 follow-up scenarios). `metrics.sampling` in `comparison_metamorphic.json` records the tests actually run.
- The comparison screen's own join (`buildProperties`, decision D9) is not checked: S1 is this evaluation's join and S2 is the server's CSV, so the alignment the screen shows is untested. It is a registered known exclusion of `E-RO5`, and the evidence records `browser_check.performed = false`.
- An edge case that cannot be set up because the application's own save gate refuses it is reported as `not_observable`, which is not a failure.
- Every RO5 study logs to the console and to `validation/logs/ro5/<study>.log` and refreshes `<study>.status.json` every 15 seconds (see the RO4 paragraph on logs and liveness): `python -m validation.common.ro4_log --ro 5 --watch` shows which study is running, and which stage and counter it has reached.

**Evidence.** `outputs/ro5/`. The raw exports under `artifacts/exports/` are not version-controlled; each export's SHA-256 is recorded in `export_contract.json`.

**Run.** `bash Evaluation/run_validations.sh RO5 --strict --rerun`.

## 9: Supporting properties

The two properties the thesis asserts outside the research question, `C-TENANT-ISOLATION` and `C-SINGLE-COMMAND`, pass through the same evidence and traceability machinery as RO1 to RO5. Neither answers an RQ clause, and each registers that in its own claim entry, which the traceability matrix prints in place of an empty cell.

**Each study owns its stack.** Like a selected objective, each supporting study runs in a Compose project, container/volume/network name set and host port range of its own: tenant isolation in `arrowmapper-validation-isolation` on 8160/7360/55492/5160 with the suffix `_isolation`, single-command deployment in `arrowmapper-validation-deploy` on 8170/7370/55502/5170 with `_deploy`. Each brings its stack up from one `docker compose up -d`, waits for the backend's own ontology-provisioning log line (the health endpoint answers "ok" without ever asking GraphDB), seeds the five fixture companies through the application API, and removes the stack when it ends. Neither shares a database, a store, a port or a container with the other or with any objective, and neither ever starts the ordinary application. Both run after every objective and after the shared stack is removed, so the host runs one stack at a time. `ARROWMAPPER_SUPPORTING_REUSE_STACK=1` runs the isolation study against a stack that is already up, for debugging only; the study records that in its limitations.

`supporting_tenant_isolation.py` runs two populations. The **randomised population** draws 100 attacker-victim pairs per seed over the ten supporting seeds and fires one read probe and one write probe per pair, chosen deterministically from the registered sets, giving 1,000 read and 1,000 write probes. Every probe is fired twice, once against the victim's identifier and once against a UUID that exists nowhere; a probe is *blocked* at 403 or 404 (the audit route is scoped rather than refused, and is judged on returning no rows), and it *discloses existence* when status or body differ between the two responses. The **registered case population** runs the 54 cases of `config/supporting_cases.yaml` — documents, identifier substitution, audit, roles, company records, membership, sessions and the comparison carve-out — each judged against a status and a set of named facts fixed before the run. That file also carries the probe sets, the route lists and the frozen decisions D1 to D11, and is hash-pinned in `preregistration.yaml`: a case id with no implementation, or an implementation with no case id, refuses the run. Cases marked *registered behaviour* (the cross-company administrator reads and writes, self-service membership, the surviving post-logout token, the NULL-user audit rows, the public company list and the comparison carve-out) are reported with their counts and do not decide the verdict. Beside the probes, owners re-read their own documents, every victim's version chain is re-counted after every refused write, and the carve-out is confirmed to still answer. Evidence: `outputs/supporting/tenant_isolation.json` with a per-probe `observations.csv`.

`supporting_single_command_deployment.py` runs ten clean and ten restart-mode bring-ups, timed from `up -d` to every service healthy. It checks four of four healthy, reads the backend log for the provisioning outcome (loaded on a clean run, already loaded on a restart), and compares the sorted equipment-class IRIs the application serves across runs, so repeatability means more than "it started". Only the first clean run builds the images; that run's time is reported separately and excluded from the medians, which are reported per mode with the host and the Docker Engine and Compose versions.

**Run.** `bash Evaluation/run_validations.sh SUPPORTING --strict --rerun` for both, or `SUPPORTING-ISOLATION` / `SUPPORTING-DEPLOY` for one of them, which clears only that study's evidence and, with `--strict`, is judged on that study's own claim. `C-TENANT-ISOLATION` also cites `ro4/invariants.csv`, so it stays `pending` until RO4 has run however well its own probes went; Chapter 7 reports the two sources separately.

## Sharded execution: objectives as pipelines of sequential workers

Unless `ARROWMAPPER_PARALLEL=0`, `run_validations.sh` runs each of RO1 to RO5 through `validation/shard_runner.py` instead of one study after another on a shared stack. The scheduler, not the shell, owns the stacks of those objectives.

- **A worker** is an isolated stack (Postgres, GraphDB and backend, plus the front end for RO2) that runs the studies of its share of the ten registered seeds one after another. Compose project `arrowmapper-validation-roN-wK`, container suffix `_roN_sK`, host ports from block 100 upward (the first block whose four ports are all free).
- **How many workers** comes from `parallel_slots.plan_workers`: 90% of the cores, and 90% of the memory Docker has free (its limit less what the running containers already use), divided by what one stack is taken to need (2 cores, 2 GiB; `ARROWMAPPER_STACK_CORES`, `ARROWMAPPER_STACK_MEMORY_GIB`, `ARROWMAPPER_PARALLEL_SHARE`), never more than there are seeds, and never more workers than are needed to finish in the same number of rounds (ten seeds take two rounds on five workers and on six, so five start). `ARROWMAPPER_MAX_WORKERS` caps the pool. The stacks stay up from the first stage to the end of the objective. `ARROWMAPPER_OVERLAP_PROCESSES=1` (off by default, experimental) starts RO1's stack-free ROBOT stage beside the round trip, sized on the cores the stacks leave free. RO1's ROBOT checks need no stack and are sized on cores and host memory (3 cores and 0.75 GiB per process, a running ROBOT JVM peaked at 0.25 GiB; memory is read four times, 4 s apart, and the largest reading is used because Docker's VM keeps the memory of just-removed stacks for a while).
- **Order within an objective** is fixed by `PIPELINES`: single studies, divided studies, merges, then whatever reads the merged files. RO4's invariants read the merged state-machine file; RO3's metamorphic relations read the merged `observations.csv`; the RO5 privacy and consumer studies read the merged exports.
- **A divided study** accepts `--seed-indexes`, `--shard-out DIR` and `--merge-from DIR` (`common/sharding.py`). With `--shard-out` it collects raw per-seed results and writes them under `logs/<ro>/shards/`, outside `outputs/`, so `finalize_outputs.discover_evidence` can never take a shard for a study result. With `--merge-from` it needs no stack: it reads every shard and reaches its metrics and verdict through the same aggregation code an undivided run uses. With neither it behaves as it always did.
- **Results do not depend on the number of workers.** A seed is measured on a store holding only its own uploads (RO1 clears the previous seed's uploads between seeds); every sample drawn across seeds is drawn over the whole registered design before a worker keeps its share (RO5's fault-sensitivity and follow-up samples, RO3's metamorphic sample); cases that depend on a seed's position keep its position in the full list (RO3's per-seed case indexes and tier-B extras, RO5's case numbering).
- **Log.** `logs/<ro>/<ro>_scheduler.log` says how the pool was sized, when each worker started (with its seeds and ports), when each worker's studies started and finished, when all `N sequential process(es)` finished, what was merged, and the peak Docker memory of the stage. Each worker's studies log to `logs/<ro>/<study>__wK.log`.

A run limited with `ARROWMAPPER_SEED_INDEXES=0,1,2` runs those seeds and leaves every affected verdict `pending`, as any shortened run does.

Edits made after the last full run reset `criteria_fixed_before_run` in `final_manifest.json` until the evidence is regenerated, because that flag compares the newest `config/` modification time with the earliest evidence timestamp. `config/claims.yaml` is the exception: the pipeline writes each claim's verdict back into it (`pending`, then `supported`), so its modification time cannot tell an edit from a result. It is judged by content instead. `claims_criteria.sha256` (beside the package, not in `config/`) holds the hash of `claims.yaml` with every verdict value set to `supported`; the manifest's `claims_criteria` block records that hash for the present file and whether it matches (`criteria_match_registered`), and `criteria_fixed_before_run` needs it to match as well as every other `config/` file to be older than the first evidence. After a run in which every claim is supported the file itself equals the registered hash (`file_equals_registered`). A deliberate change to the criteria text is registered with `python validation/finalize_outputs.py --register-claims-criteria`, and the new file is committed.

## 10: Reproducibility package and final manifest

`finalize_outputs.py` runs after every `--rerun` and after a plain evidence check. It validates every evidence file against `config/evidence_schema.json` and its SHA-256 sidecar (accepting a sidecar that matches only after Windows line endings are turned back into LF, and listing those files), then writes `outputs/supporting/summaries/<objective>.md`, `evidence_index.csv`, the SVG figures under `outputs/supporting/figures/` and `final_manifest.json`, which records the environment, the pinned inputs, the registered configuration with its modification times, every study's verdict and checksums for the output files.

The traceability matrix is generated twice on every path: once before the finaliser, which is where each claim's verdict is recomputed from its own evidence and written back into `claims.yaml`, and once after it, which is the matrix the thesis cites. Generating it last (decision D10) is what makes the verdicts and checksums it records the ones the frozen evidence supports; a matrix generated mid-run records a state that no longer exists.


# Validation external-tool code map

This map identifies the evaluation-owned code used to run and interpret ROBOT, HermiT, OOPS!, pySHACL, and the browser check. None of these paths changes the production backend or frontend.

## Entry points and configuration

| File | Function or section | Responsibility |
|---|---|---|
| `Evaluation/run_validations.sh` | `usage`; runner body; `owns_its_stack`; `stop_validation_stack` | Accepts an optional `RO1`--`RO5`, `SUPPORTING`, `SUPPORTING-ISOLATION` or `SUPPORTING-DEPLOY` selector, verifies inputs, selects studies before startup, bootstraps RO1 tools when applicable, starts the shared stack only for studies that need one, seeds users, runs the selected studies, defers the supporting studies that start their own stack until the shared one is gone, and generates the matrix last. |
| `Evaluation/validation/shard_runner.py` | `PIPELINES`, `Pipeline`, `Worker`, `partition`, `fewest_workers` | Runs one objective as a pipeline of sequential workers: sizes the pool, starts one stack per worker, runs each divided study over its seeds, merges, and moves on; logs every worker's start and finish. |
| `Evaluation/validation/parallel_slots.py` | `plan_workers` | The worker count: 90% of free cores and Docker memory, per-worker reservations from the environment, never more than the units of work. |
| `Evaluation/validation/common/sharding.py` | `add_arguments`, `select`, `write_shard`, `read_shards`, `order_by_seed` | The `--seed-indexes`, `--shard-out` and `--merge-from` contract of a divided study, and the helpers that put per-seed records back in registered order. |
| `Evaluation/validation/clear_ro_outputs.py` | `clear_ro_output`, `main` | For a selected RO only, validates the exact `outputs/ro1`--`outputs/ro5` boundary and removes its stale generated evidence while preserving `.gitkeep`. `outputs/supporting/` is only ever cleared file by file, because the matrix, the fixture record and the toolchain record are not owned by a supporting study. |
| `Evaluation/validation/common/supporting.py` | `Stack`, `started_stack`, `require_supporting_environment` | One stack per supporting study (project, container suffix, ports), brought up from a single `docker compose up -d`, provisioning read from the backend log, fixtures seeded through the API, and the stack removed afterwards; plus the hash check on the registered cases and the guarded probe-account writes two registered cases need. |
| `Evaluation/validation/common/supporting_cases.py` | `build_fixture`, `HANDLERS`, `check_catalogue`, `run_registered_cases` | The mechanics of the 54 registered tenant-isolation cases, kept apart from their expectations so the two cannot drift: a case id with no handler, or a handler with no case id, refuses the run. |
| `Evaluation/validation/config/tools.yaml` | `robot`, `python_packages`, `python_package_artifacts`, `browser` | Pins the ROBOT version/download/checksum, Python package versions, the pySHACL wheel checksum, and Playwright browser. |
| `Evaluation/validation/bootstrap_tools.py` | `ensure_packages` | Installs or verifies the exact evaluation Python package versions and verifies registered distribution hashes before installation. |
| same | `ensure_robot` | Downloads the pinned ROBOT jar when absent, verifies SHA-256, requires Java, and checks the ROBOT version. |
| same | `ensure_browser` | Installs Chromium and proves it launches headlessly. |
| same | `main` | Writes `outputs/supporting/toolchain.json` and returns the verified ROBOT jar path to the runner. |
| `Evaluation/validation/ro1_external_tool_checks.py` | `_sample_by_seed` | Selects one registered generated output per seed for expensive external checks. |
| same | `execute` | Coordinates the ROBOT baseline, HermiT result inspection, mutation controls, OOPS scan, metrics, and evidence. |
| same | `main` | Implements the `--sample-limit` smoke-run interface. |

## ROBOT

| File | Function | Responsibility |
|---|---|---|
| `Evaluation/validation/common/ro1_tools.py` | `robot_command` | Resolves the pinned jar or configured ROBOT executable. |
| same | `run_command` | Runs a tool with captured command, exit code, output, elapsed time, and timeout status. |
| same | `tool_version`, `tool_provenance` | Records ROBOT, Java, jar hash, and command-file provenance. |
| same | `materialize_offline_inputs` | Produces recorded import-free copies of the pinned PCA/IDO files, preventing mutable network imports. |
| same | `run_robot_pipeline` | Runs `merge`, HermiT-backed `reason`, SPARQL `verify`, `report`, and `convert` in sequence and retains every output. |
| same | `compare_robot_conversion` | Reparses ROBOT's RDF/XML output and compares the logical RDF graph after excluding OWLAPI-added declarations and ontology headers. |
| same | `run_robot_verify` | Runs the registered SPARQL rules against copied mutation files. A non-zero ROBOT result means the expected violation was detected. |
| same | `mutate_turtle` | Creates wrong-property, missing-filler-category, and unsatisfiable-class positive controls without changing production output. |

The SPARQL rules are `rules/ro1_invalid_property.rq`, `rules/ro1_missing_filler.rq`, and `rules/ro1_nonblank_restriction.rq`.

## HermiT

HermiT is supplied by and invoked through the pinned ROBOT jar.

| File | Function | Responsibility |
|---|---|---|
| `Evaluation/validation/common/ro1_tools.py` | `run_robot_pipeline` | Runs the baseline `robot reason --reasoner hermit` step after the offline merge. |
| same | `run_hermit_reasoning` | Merges a copied contradiction mutation with the offline pinned inputs and runs HermiT as a positive control. |
| same | `inspect_reasoned_graph` | Checks expected restriction entailment and enumerates named classes equivalent or subordinate to `owl:Nothing`. |
| `Evaluation/validation/ro1_conformance_reasoning.py` | `execute` | Combines exhaustive structural evidence with the sampled HermiT evidence for the bounded conformance verdict. |

## OOPS!

| File | Function | Responsibility |
|---|---|---|
| `Evaluation/validation/common/ro1_tools.py` | `scan_oops` | Parses the preserved Turtle, serialises the same RDF graph as RDF/XML for the OOPS XML protocol, submits it over HTTPS, rejects HTTP/invalid-XML/service-error responses, extracts pitfall codes, and hashes the raw response. |
| `Evaluation/validation/ro1_external_tool_checks.py` | `execute` | Calls `scan_oops` once per sampled seed and reports `oops_complete` separately as diagnostic evidence. |

OOPS findings are diagnostic. The full runner enables the approved synthetic-module submission; set `ARROWMAPPER_RO1_OOPS=0` for an offline run.

## Browser

| File | Function | Responsibility |
|---|---|---|
| `Evaluation/validation/ro1_builder_workflow.py` | `run_browser_smoke` | Logs in as the fixture administrator, selects a class/quality/activity, saves the mapping, runs the Generate Ontology dialog through its `Process` action, and retains a screenshot. |
| `Evaluation/validation/bootstrap_tools.py` | `ensure_browser` | Proves the pinned Playwright Chromium executable launches before the evaluation begins. |

## SHACL

| File | Function | Responsibility |
|---|---|---|
| `Evaluation/validation/common/ro3_shacl.py` | `generated_shapes`, `write_shapes` | Generates the RO3 shapes from the registered catalogue and records their SHA-256. |
| same | `render_document`, `validate_document_shacl` | Renders a validation request as RDF and executes the pinned pySHACL engine, preserving result tuples and engine failures. |
| `Evaluation/validation/ro3_shacl_differential.py` | `execute` | Runs the planted-fault controls, then all clean documents and the registered per-cell sample through SHACL over facts read from the graphs, triages every disagreement among production, oracle and SHACL, and reduces the first twenty. |
| `Evaluation/validation/ro3_shacl_differential.py` | `shacl_verdict` | The differential's own verdict and the counts behind it. |
| `Evaluation/validation/ro3_layer_ablation.py` | `ablation_verdict` | The ablation's own verdict. |

## Tests and evidence

Focused tests are in `Evaluation/validation/tests/test_ro1.py`, especially `Ro1MutationTests`, `Ro1GuardTests.test_authenticated_request_relogs_once_after_401`, and `Ro1GuardTests.test_graphdb_retries_a_transient_server_error`.

The combined external result is `Evaluation/validation/outputs/ro1/external_tools.json`. Tool artifacts are retained under `Evaluation/validation/outputs/ro1/artifacts/external_tools/`, and the installed-tool record is `Evaluation/validation/outputs/supporting/toolchain.json`.
