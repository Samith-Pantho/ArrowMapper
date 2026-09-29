# RO1 external-tool code map

This map identifies the evaluation-owned code used to run and interpret ROBOT, HermiT, OOPS!, and the browser check. None of these paths changes the production backend or frontend.

## Entry points and configuration

| File | Function or section | Responsibility |
|---|---|---|
| `Evaluation/run_validations.sh` | `usage`; runner body; `stop_validation_stack` | Accepts an optional `RO1`--`RO5` selector, verifies inputs, selects studies before startup, bootstraps RO1 tools when applicable, starts the isolated stack, seeds users, runs only the selected RO (or all ROs), and stops the stack. |
| `Evaluation/validation/clear_ro_outputs.py` | `clear_ro_output`, `main` | For a selected RO only, validates the exact `outputs/ro1`--`outputs/ro5` boundary and removes its stale generated evidence while preserving `.gitkeep`. |
| `Evaluation/validation/config/tools.yaml` | `robot`, `python_packages`, `browser` | Pins the ROBOT version/download/checksum, Python package versions, and Playwright browser. |
| `Evaluation/validation/bootstrap_tools.py` | `ensure_packages` | Installs or verifies the exact evaluation Python package versions. |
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

## Tests and evidence

Focused tests are in `Evaluation/validation/tests/test_ro1.py`, especially `Ro1MutationTests`, `Ro1GuardTests.test_authenticated_request_relogs_once_after_401`, and `Ro1GuardTests.test_graphdb_retries_a_transient_server_error`.

The combined external result is `Evaluation/validation/outputs/ro1/external_tools.json`. Tool artifacts are retained under `Evaluation/validation/outputs/ro1/artifacts/external_tools/`, and the installed-tool record is `Evaluation/validation/outputs/supporting/toolchain.json`.
