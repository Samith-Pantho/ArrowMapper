# ArrowMapper claim traceability

Git commit: `89d8a71661a5a84b29fd476d9d7d43d04ed4c24a`

- RQ clauses registered: 8
- Detailed claims registered: 17
- Evaluation coverage: 8/8
- Independent-oracle coverage: 8/8
- Claims with complete evidence: 3/17
- Unresolved claims: 14
- Claims asserting more than their evidence: 0
- Claims with no machine-readable evidence verdict: 14
- Claims resting on evidence from a dirty working tree: 3

| Claim | RO | Test scale | Requirements | Evaluation | Evidence | Verdict |
|---|---|---|---|---|---|---|
| C-RQ-DEFINE | RO1 | All 234 equipment classes across 15 registered seeds (3,510 generated class/seed cases), with all 144 qualities and 42 activities covered across the generated inputs. | FR9, FR10, FR11, FR12 | E-RO1 | `ro1/builder_workflow.json` (present), `ro1/selection_fidelity.json` (present), `ro1/competency_questions.json` (present), `ro1/conformance_reasoning.json` (present), `ro1/external_tools.json` (present), `ro1/template_oracle.json` (present), `ro1/semantics.csv` (present) | not_supported |
| C-RO1-ROUNDTRIP | RO1 | All 234 equipment classes across 15 registered seeds: 3,510 file-to-GraphDB-to-API round trips. | FR9, FR11, FR12 | E-RO1 | `ro1/builder_workflow.json` (present), `ro1/selection_fidelity.json` (present), `ro1/all_class_roundtrip.json` (present), `ro1/external_tools.json` (present) | not_supported |
| C-RO1-ISOLATION | RO1 | Named-graph and core-hash invariants checked for all 3,510 RO1 class/seed round trips. | FR9, FR12 | E-RO1 | `ro1/all_class_roundtrip.json` (present), `ro1/external_tools.json` (present) | not_supported |
| C-RQ-CREATE | RO2 | All 234 equipment classes across 15 registered seeds: 3,510 guided mapping scenarios. | FR10, FR11, FR13, FR14 | E-RO2 | `ro2/selection_correctness.json` (missing), `ro2/unit_entailment.json` (missing) | pending |
| C-RO2-SELECTION | RO2 | All 234 equipment classes across 15 registered seeds, evaluated with reasoning enabled and with the no-reasoning ablation. | FR10, FR11, FR13, FR14 | E-RO2 | `ro2/selection_correctness.json` (missing), `ro2/unit_entailment.json` (missing) | pending |
| C-RO2-COST | RO2 | 234 equipment classes x 15 registered seeds = 3,510 instrumented walkthroughs and KLM calculations. | FR10, FR11, FR13, FR14 | E-RO2 | `ro2/walkthrough_runs.csv` (missing), `ro2/klm_model.csv` (missing) | pending |
| C-RQ-VALIDATE | RO3 | At least 100 cases for every registered defect-operator x stratum x company-ontology condition cell, repeated under C0-C4. | FR16, FR17, FR18, FR19, FR20 | E-RO3 | `ro3/metrics.json` (missing), `ro3/shacl_agreement.csv` (missing) | pending |
| C-RQ-SEVERITY | RO3 | At least 100 cases for every relevant operator x stratum x C0-C4 cell, each with pre-registered expected severity, row, and field. | FR16, FR17, FR18, FR19, FR20 | E-RO3 | `ro3/fault_catalogue.json` (missing), `ro3/observations.csv` (missing), `ro3/metrics.json` (missing) | pending |
| C-RO3-LAYERS | RO3 | The complete RO3 case set is run once with all four layers and four more times with one layer removed, under every C0-C4 condition. | FR16, FR17, FR18, FR19, FR20 | E-RO3 | `ro3/ablation.csv` (missing), `ro3/metrics.json` (missing) | pending |
| C-RQ-SAVE-GATE | RO3, RO4 | At least 100 save attempts for each decision class (pass, warning, error, incomplete, and validation unavailable), distributed across 15 seeds. | FR15, FR16, FR17, FR18, FR19, FR20 | E-RO3, E-RO4 | `ro4/validation_gate.json` (missing), `ro4/invariants.csv` (missing) | pending |
| C-RQ-VERSION-AUDIT | RO4 | 10,000 generated state-machine operations per seed across 15 seeds: at least 150,000 state transitions. | FR5, FR6, FR7, FR8, FR15, FR23, FR24 | E-RO4 | `ro4/state_machine_runs.json` (missing), `ro4/invariants.csv` (missing) | pending |
| C-RO4-RECOVERY | RO4 | At least 100 forced transaction failures and 100 concurrent-save batches per seed across 15 seeds. | FR6, FR7, FR15, FR23 | E-RO4 | `ro4/invariants.csv` (missing), `ro4/transaction_failures.json` (missing), `ro4/concurrent_saves.json` (missing) | pending |
| C-RQ-COMPARE | RO5 | All 234 classes x 15 seeds x company counts 2-5 x overlap levels 0, 0.25, 0.5, and 1: 56,160 base comparison scenarios before metamorphic transformations. | FR4, FR21 | E-RO5 | `ro5/comparison_metamorphic.json` (missing) | pending |
| C-RO5-EXPORT | RO5 | All 234 classes across 15 seeds: 3,510 exported contracts, each parsed by the independent consumer. | FR22 | E-RO5 | `ro5/export_contract.json` (missing), `ro5/independent_consumer.json` (missing) | pending |
| C-RO5-PRIVACY | RO5 | All 3,510 RO5 class/seed exports are recursively inspected for forbidden internal fields, values, and peer-company leakage. | FR22 | E-RO5 | `ro5/export_privacy.json` (missing) | pending |
| C-TENANT-ISOLATION | supporting | At least 100 cross-tenant read/write probe pairs per seed across 15 seeds, plus an isolation check after every RO4 state transition. | FR4, FR21, FR23 | E-SUPPORTING, E-RO4 | `supporting/tenant_isolation.json` (missing), `ro4/invariants.csv` (missing) | pending |
| C-SINGLE-COMMAND | supporting | 15 clean deployments and 15 restart-mode deployments, with health, provisioning, hashes, and functional agreement recorded for every run. | — | E-SUPPORTING | `supporting/single_command_deployment.json` (missing) | pending |
