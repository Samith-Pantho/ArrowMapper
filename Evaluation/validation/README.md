# ArrowMapper validation package

This package holds the pre-registered, reproducible evaluations used as reproducible evaluation evidence. It is separate from production code and does not replace the older scripts in `Evaluation/`.

The files under `config/` are JSON-compatible YAML so the foundation commands require only the Python standard library. RO-specific ontology studies may additionally require `rdflib`, reasoners, SHACL tooling, Hypothesis, Playwright, PostgreSQL, and the running application stack.

Run the Phase 2 foundation checks from the repository root:

```bash
bash Evaluation/run_validations.sh --foundation-only
```

This command verifies all pinned input hashes and regenerates the claim traceability report under `outputs/supporting/`. Pending verdicts and missing evidence are expected until the RO-specific studies are implemented and run. Use `claim_traceability.py --strict` only for the final evidence package.

Database-backed studies run only against the isolated stack in `Evaluation/docker-compose.validation.yml`. The stack contains `test-db`, a separate GraphDB, a test backend, and a test frontend on ports 55432, 7300, 8100, and 5100. The ordinary ArrowMapper database and GraphDB are not used. The runner enables this stack only when RO-specific scripts exist and stops it after the run; set `ARROWMAPPER_VALIDATION_KEEP_STACK=1` only while debugging.

After the isolated backend becomes healthy and before an RO study starts, the runner executes `seed_test_data.py`. Following the API-based pattern in `Evaluation/Testing/seed_test_data.py`, it reuses or creates Company A through Company E, signs up one standard user and one administrator for each company, and promotes the administrator accounts through the system-admin API. The deterministic account catalogue is in `config/test_fixtures.yaml`. Company A/B retain the legacy `a@a.com` and `b@b.com` users used by earlier evaluation scripts. Fixture setup is idempotent and refuses non-loopback API targets or database names without the `_test` suffix. A password-free record of the resolved company and user IDs is written to `outputs/supporting/test_fixtures.json` for the study scripts and reproducibility archive.

New evaluation code must obtain its database target through `common.test_database.require_test_database()`. This requires `ARROWMAPPER_VALIDATION_MODE=1`, reads only `ARROWMAPPER_VALIDATION_DATABASE_URL`, and rejects any database name that does not end in `_test`. After connecting, call `assert_connected_test_database()` before creating or deleting fixtures.

The traceability chain is:

```text
RQ clause -> RO -> requirement -> application component
-> evaluation -> independent oracle -> evidence file -> verdict
```

Do not edit generated evidence to make a criterion pass. Update the implementation or preregistration transparently, retain failed observations, and report deviations from the registered design.
