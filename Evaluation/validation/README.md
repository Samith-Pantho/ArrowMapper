# ArrowMapper validation package

This package holds the pre-registered, reproducible evaluations used as reproducible evaluation evidence. It is separate from production code and does not replace the older scripts in `Evaluation/`.

The files under `config/` are JSON-compatible YAML so the foundation commands require only the Python standard library. RO-specific ontology studies may additionally require `rdflib`, reasoners, SHACL tooling, Hypothesis, Playwright, PostgreSQL, and the running application stack.

Run the foundation checks from the repository root:

```bash
bash Evaluation/run_validations.sh --foundation-only
```

This command verifies all pinned input hashes and regenerates the claim traceability report under `outputs/supporting/`. Pending verdicts and missing evidence are expected until the RO-specific studies are implemented and run. Use `claim_traceability.py --strict` only for the final evidence package.

Run every implemented RO evaluation with `bash Evaluation/run_validations.sh`, or pass one case-insensitive RO selector to run only that objective inside a fresh isolated stack, for example `bash Evaluation/run_validations.sh RO1`. Valid selectors are `RO1` through `RO5` and `SUPPORTING`. A selected RO is resolved before Docker starts; when no scripts exist for it, the runner exits with an error without changing evidence or starting the stack. A valid selected run clears only that RO's previous generated evidence under `outputs/roN/` while preserving `.gitkeep`, regenerates traceability without stale results, starts the validation stack, creates the deterministic companies and users, runs only the matching scripts, regenerates traceability again, and shuts the stack down. An all-RO run does not perform this per-RO cleanup.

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

**What each layer reads.** Layers 1 (completeness) and 2 (IRI syntax) read the company's own fields, including `internalUri`. Layers 3 (term existence) and 4 (class-property applicability) read PCA URIs only: the section class, the quality `pcaUri` and `uom`, and the activity `pcaUri`. They never look up or license a company address, because the PCA reference repository does not hold company terms. A class is licensed for a filler when a `someValuesFrom` restriction on the class or a named superclass declares that filler or any specialisation of it.

**Installed-template setups.** The study runs under five conditions, C0 to C4. The conditions are defined on PCA terms: C0 installs no template module (every PCA term exists and none is licensed for any class), C1 the complete template the application generated (every selected pair licensed), C2 the same module with its restrictions removed (declared, unlicensed), C3 a seeded half of the restrictions, and C4 every restriction moved to the wrong class, the wrong property, or both. The expected report for a document therefore changes with the condition, and the oracle works it out from the installed graph.

**Studies.** The runner executes them in the order declared by `RO3_ORDER`, so `--from STEP` can resume at a later one (by name or by number, as for RO1 and RO2) when the files it reads are still on disk:

1. `ro3_validation_effectiveness.py` is the main study. For each of the ten RO3 seeds and each of the five conditions it installs the seed's template and the condition's company graph as one named graph, builds the documents from `config/ro3_fault_catalogue.yaml`, works out the expected `(layer, section, row, field, severity)` tuples with the independent oracle, writes those answer keys to `outputs/ro3/artifacts/manifests/<seed>-<condition>.json` with their SHA-256 **before the first request**, and then sends every document. Per condition it sends 4,277 requests: 2,340 clean documents, 660 single faults (the 19 registered fault operators, ten cases per cell, one per seed), 807 layer combinations (generated once, under the first seed), 130 pairwise shape rows, 230 positive controls, 60 blind spots (including the two that put an absent or other-class company address in a row and expect silence from layers 3 and 4), 40 boundary controls and 10 mixed-address controls. That is 21,385 requests over C0 to C4, plus one store-down control. It also runs the empty-graph control: the answers are compared with those of an oracle that knows no ontology, and that comparison must fail for clean and for faulty documents. It refuses to start when the catalogue no longer matches its registered hash or when the store already holds evaluation graphs. Its `metrics.json` is provisional until `ro3_verdict.py` runs. Progress is printed every 500 requests, for example `RO3 validation effectiveness: 500/21385: 180 warnings in completeness, 86 errors in IRI syntax, 1230 errors in term existence, 1230 warnings in class-property applicability`.
2. `ro3_metamorphic_relations.py` sends 100 documents spread over seeds, conditions, operators and shapes and checks four relations: the same answer twice, reordered sections, an added clean section, and the removed faulty row. It installs each condition graph in the same bounded batches as the main study (`ARROWMAPPER_RO3_CONDITION_BATCH_SIZE`), because one request carrying a whole graph can outlast the backend's request budget. A determinism difference stops the run before the later studies read an unsteady application.
3. `ro3_layer_ablation.py` takes the stored answers and removes one layer at a time for each condition (4 x 5 experiments), counting detection lost, severity lowered, decisions changed and the overlap between layers.
4. `ro3_shacl_differential.py` renders each sampled document as RDF and checks it with SHACL shapes generated from the catalogue into `outputs/ro3/artifacts/shapes.ttl` on each run, executed by the pinned pySHACL 0.25.0 (installed with `--no-deps` only after its wheel's SHA-256 is verified). Agreement is independent for layers 1 and 2; for layers 3 and 4 it checks the constraint logic over facts read from the graphs by SPARQL, and `shacl_agreement.csv` carries that caveat on every row. Planted-fault controls run first. Each disagreement among the oracle, the application and SHACL is triaged as a production defect, a SHACL encoding difference, an oracle defect or an open policy question, and the first twenty are reduced to a smallest document.
5. `ro3_iri_differential.py` compares the oracle's RFC 3987 recogniser, the application and the SHACL pattern on at least 10,000 strings for each of four input levels (random characters, glued pieces, a weighted grammar, and the real addresses of the clean documents), with nearby strings added after every tenth one. The empty string and a lone `-` are registered policy exemptions and are counted separately.
6. `ro3_verdict.py` gives `C-RQ-VALIDATE`, `C-RQ-SEVERITY` and `C-RO3-LAYERS` their verdicts separately from the ablation, both differentials and the controls, rewrites `metrics.json` with them (keeping the provisional ones beside them) and derives the objective verdict.

**Registered inputs.** `config/ro3_fault_catalogue.yaml` holds every transformation rule, the required-field table, the IRI generation grammar, every positive-control, blind-spot and boundary input, the tier B constraints, the level-three IRI grammar and the expected behaviours of the boundary controls. Its SHA-256 is recorded in `preregistration.yaml`, and the study refuses to start if the file differs. `common/ro3_model_check.py` enumerates the valid tier B combinations independently of the generator.

**Parallel requests.** Effectiveness uses five deterministic class shards for every seed: 47, 47, 47, 47 and 46 of the 234 classes. Once the parent has installed and frozen a seed/condition graph, five independently authenticated sessions submit those shards concurrently. Progress remains global and is prefixed by the completing shard (`[1]` through `[5]`); completed rows are merged back into registered schedule order before evidence is written. Atomic JSON, CSV and checksum replacement retries transient file-lock errors five times by default; set `ARROWMAPPER_EVIDENCE_WRITE_RETRIES` to a non-negative integer to change the count.

**Failures and retries.** An observed failure outranks an incomplete run. A request that fails is not retried and is counted as a server error. Signing in, GraphDB queries and removals, and uploads are retried where repeating them is harmless (`ARROWMAPPER_VALIDATION_LOGIN_RETRIES`, `ARROWMAPPER_VALIDATION_GRAPHDB_RETRIES`, `ARROWMAPPER_VALIDATION_LOAD_RETRIES`), and a graph removal may take up to `ARROWMAPPER_VALIDATION_DROP_TIMEOUT` seconds (900 by default) because the reasoner has to retract what the graph produced.

**Evidence.** `outputs/ro3/` (`observations.csv`, `coverage_matrix.csv`, `ablation.csv`, `shacl_agreement.csv`, `metrics.json` and the artifacts below it).

**Run.** The registered command is `bash Evaluation/run_validations.sh RO3 --strict --rerun`, with 10 cases per single-fault cell (one per seed) and 10,000 IRI strings per level. For harness development only, `ARROWMAPPER_RO3_CASES_PER_CELL` and `ARROWMAPPER_RO3_IRI_CASES_PER_LEVEL` may shorten the run, and `ARROWMAPPER_RO3_CONDITION_BATCH_SIZE` sets the size of each condition-graph load; shortened evidence remains `pending` and is not citable as the registered study.

## 7: RO4 versioning, audit and save-gate validation

RO4 asks whether saving, versioning, auditing and the save gate stay correct over long sequences of operations. It is evaluation-only: it drives the public document API as the Company A standard user (a Company B user supplies the isolation probes, an administrator the audit cross-check) and reads PostgreSQL directly and read-only. Nothing in `backend/` or `frontend-react/` changes.

**Studies.** The runner executes them in the order declared by `RO4_ORDER`, and each reads what the earlier ones wrote:

1. `ro4_state_machine.py` runs a command-sequence property test: 10,000 generated operations per registered seed over ten seeds (100,000 transitions). Operations and their weights and floors are registered in `config/ro4_operations.yaml`, and each seed's sequence is built by construction (never filtered) from payload pools made by the RO3 generator against a seed-specific C1 store fixture. Every payload is sent once to the validation route before the sequence runs, and a payload the oracle and the route disagree on is dropped and counted as a generator fault, never as an application result. A model of the expected state is kept beside the system and never read from it. After every operation the direct database reader takes a snapshot of the affected document and the fourteen invariants (`config/ro4_invariants.yaml`) are evaluated. A failing sequence is reduced by re-execution, and the reduced sequence is stored. Three metamorphic relations and a wrong-tenant read on every version endpoint close each seed. Per-step snapshots are written to `outputs/ro4/artifacts/steps/<seed>.jsonl.gz`; they are not version-controlled, and each file's SHA-256 is in `state_machine_runs.json`.
2. `ro4_invariants.py` replays every recorded step offline, re-evaluates all fourteen invariants and writes `invariants.csv` (per seed and invariant: steps checked, violations, the first violating step, the registered-manifest hash). It also records the checker controls: a wrong model and a wrong database must each produce a violation, and an empty document must leave every invariant satisfied and unchecked.
3. `ro4_validation_gate.py` exercises the five decision classes of `config/ro4_decision_table.yaml` (pass, warning, error, incomplete, unavailable mid-sequence), at least 100 attempts each over the ten seeds, plus four controls: a forged verdict, a malformed payload (400, no audit row), an empty section list and a legacy-shaped payload (both registered consequences of the gate reading different keys than persistence).
4. `ro4_transaction_failure.py` injects the duplicate-URI rollback trigger (at least 100 per seed), an over-long unit as a confirmatory case, and a bounded crash probe that kills the backend a few tens of milliseconds into a save.
5. `ro4_concurrent_save.py` runs concurrent saves of one document under one backend worker and under four. The runner restarts the backend with `docker-compose.validation.ro4-workers.yml` between the two passes and restores the deployed configuration afterwards. Run it by hand with `--mode single` and `--mode multi` and the matching `ARROWMAPPER_RO4_BACKEND_WORKERS`; a run that reached only one configuration is reported as incomplete.
6. `ro4_verdict.py` assigns the three claim verdicts separately and derives the objective verdict.

**Concurrency reporting.** The registered expectation (a conflicting save returns 500) is reported per batch: a batch whose two saves did not overlap is `serialised`, and a multi-worker run with any serialised batch is `partially_supported`.

**Evidence.** `outputs/ro4/`.

**Run.** `bash Evaluation/run_validations.sh RO4 --strict --rerun`. `--steps`, `--attempts`, `--injections` and `--batches` shorten a smoke run; a shortened run is `pending`. RO4 refuses to start on a database that already holds documents.

## 8: RO5 comparison and privacy-preserving exchange

RO5 asks whether two to five companies' mappings of the same PCA RDL class are aligned by PCA URI so that a property one company has mapped and another has not stays visible, and whether the shared JSON export discloses only what its contract declares. It is a black-box evaluation: it calls the existing comparison, document, export and authentication endpoints as the five fixture companies' standard users and changes nothing in `backend/` or `frontend-react/`. `planning/ArrowMapper_RO5_Evaluation_Logic.md` explains the design in plain language.

**Studies.** The runner executes them in the order declared by `RO5_ORDER`:

1. `ro5_comparison_metamorphic.py` builds the fixture and runs the comparison. For each of the ten RO5 seeds it installs that seed's template (RO3's condition C1, so a clean document validates to `pass`) and, for each of the four overlap levels (0, 0.25, 0.5, 1), has each of the five companies save one document that holds all 234 classes and then one follow-up version. A scenario is one class, two to five companies and one overlap level, which gives 37,440 in all, and each is evaluated on two surfaces: S1, the three comparison data endpoints joined by this evaluation's own code, and S2, the server's CSV export read back by its own parser. The expected table comes from the generator's plan and never from the application. It runs the eight comparison relations (company order, content order, identity, addition, internal renaming, union, projection and class additivity) and determinism, the differential check between S1 and S2, the thirteen edge cases of plan section 10.8, and a sensitivity run that injects ten seeded faults into the S1 reference comparator to show which relations can detect what. It writes `comparison_metamorphic.json`, `observations.csv` and the saved fixture records under `artifacts/fixtures/`.
2. `ro5_export_contract.py` exports every saved version through `GET /api/v1/documents/{id}/export`, checks each response against `config/ro5_export_contract.yaml` (required paths present with the saved value, no path outside the contract, custom blocks only on custom rows) and runs the six export relations. It keeps the raw responses, an index and an oracle file under `artifacts/exports/`, writes `export_contract.json`, and clears the documents it read, because it is the last study that needs the application.
3. `ro5_export_privacy.py` searches every kept export for the canary values the generator planted. A PCA-linked row's internal name, URI and unit must appear nowhere, a custom row's name and URI must appear exactly once inside its own block, the author's name must appear once in `Metadata.created_by`, and nothing belonging to another company may appear. Two detector controls run first. It writes `export_privacy.json`.
4. `ro5_independent_consumer.py` runs a consumer in a separate process that imports nothing from the project, reads only the export bytes and the contract, and answers five questions per export; its answers are compared with the oracle. It writes `independent_consumer.json`.
5. `ro5_verdict.py` assigns `C-RQ-COMPARE`, `C-RO5-EXPORT` and `C-RO5-PRIVACY` separately and derives the objective verdict.

**What the export discloses.** The privacy claim is selective disclosure, not anonymity, and it attaches to the JSON export only. A custom row is exported under the company's own name and URI because there is no PCA identifier to carry instead, and `Metadata.created_by` carries the author's name or email address; both are declared in the contract. The comparison screen shows peer companies' internal names and URIs by design, and any standard user can read them for any version.

**Scale and settings.**
- A run saves 200 base and 200 follow-up versions of 234-section documents, so a save can take long; `ARROWMAPPER_RO5_SAVE_TIMEOUT` (900 seconds by default) bounds it, and `ARROWMAPPER_RO3_CONDITION_BATCH_SIZE` sets the size of each template load.
- Request volume: the S2 comparison exports are sent for 26 classes per request (`sampling.s2_classes_per_request`), about 5,500 exports in all. MR8 and MR9 send their own requests, and MR9 sends each company selection's sampled classes twice as one request each. The S1 data endpoints take one version and one class per request, about 54,000 in all, and the JSON export study makes about 1,600. `metrics.requests` in `comparison_metamorphic.json` records the counts actually sent.
- `--seed-limit`, `--overlap-limit`, `--class-limit` and `--follow-up-per-stratum` shorten the comparison study for a smoke run; a shortened run stays `pending`, and the export studies read whatever fixtures it saved.
- The relation registry, the seeded faults, the edge-case expectations and the sampling are in `config/ro5_relations.yaml`, and the export contract in `config/ro5_export_contract.yaml`. Both are hash-pinned in `preregistration.yaml`.
- The sampled browser check of the comparison screen (decision D9) is not part of this run, so the browser join is recorded as untested.

**Evidence.** `outputs/ro5/`. The raw exports under `artifacts/exports/` are not version-controlled; each export's SHA-256 is recorded in `export_contract.json`.

**Run.** `bash Evaluation/run_validations.sh RO5 --strict --rerun`.

## 9: Supporting properties

`supporting_tenant_isolation.py` fires at least 100 cross-tenant read/write probe pairs per seed over the ten supporting seeds across the five fixture companies, compares each refusal with the response to an identifier that does not exist (so a refusal cannot reveal existence), and checks that owners can still read their documents, that the documented comparison carve-out still answers and that an administrator is refused by the document routes. `supporting_single_command_deployment.py` runs ten clean and ten restart-mode bring-ups of the validation Compose file in a project and ports of its own, timed from `up -d` to every service healthy. It checks four of four healthy, reads the backend log for the provisioning outcome, and compares the sorted equipment-class IRIs the application serves across runs. It runs last, after the shared stack has been removed. Select both with `bash Evaluation/run_validations.sh SUPPORTING`.

## 10: Reproducibility package and final manifest

`finalize_outputs.py` runs after every `--rerun` and after a plain evidence check. It validates every evidence file against `config/evidence_schema.json` and its SHA-256 sidecar (accepting a sidecar that matches only after Windows line endings are turned back into LF, and listing those files), then writes `outputs/supporting/summaries/<objective>.md`, `evidence_index.csv`, the SVG figures under `outputs/supporting/figures/` and `final_manifest.json`, which records the environment, the pinned inputs, the registered configuration with its modification times, every study's verdict and checksums for the output files.


# Validation external-tool code map

This map identifies the evaluation-owned code used to run and interpret ROBOT, HermiT, OOPS!, pySHACL, and the browser check. None of these paths changes the production backend or frontend.

## Entry points and configuration

| File | Function or section | Responsibility |
|---|---|---|
| `Evaluation/run_validations.sh` | `usage`; runner body; `stop_validation_stack` | Accepts an optional `RO1`--`RO5` selector, verifies inputs, selects studies before startup, bootstraps RO1 tools when applicable, starts the isolated stack, seeds users, runs only the selected RO (or all ROs), and stops the stack. |
| `Evaluation/validation/clear_ro_outputs.py` | `clear_ro_output`, `main` | For a selected RO only, validates the exact `outputs/ro1`--`outputs/ro5` boundary and removes its stale generated evidence while preserving `.gitkeep`. |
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
| `Evaluation/validation/ro3_verdict.py` | `assign`, `execute` | Assigns the three RO3 claim verdicts and derives the objective verdict from all RO3 evidence. |

## Tests and evidence

Focused tests are in `Evaluation/validation/tests/test_ro1.py`, especially `Ro1MutationTests`, `Ro1GuardTests.test_authenticated_request_relogs_once_after_401`, and `Ro1GuardTests.test_graphdb_retries_a_transient_server_error`.

The combined external result is `Evaluation/validation/outputs/ro1/external_tools.json`. Tool artifacts are retained under `Evaluation/validation/outputs/ro1/artifacts/external_tools/`, and the installed-tool record is `Evaluation/validation/outputs/supporting/toolchain.json`.
