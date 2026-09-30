# RO1 tool-surface capture (Implementation Plan §3 / §3.1)

Captured on 2026-09-30 against `Evaluation/.tools/robot-1.9.10.jar` (sha256
`16a73c074f3df359a7338a84b4e0788785fe06117f931bb9796e9619ea776105`, see
`Evaluation/validation/config/tools.yaml`), Java 17.0.19 (Temurin). Every file
in this tree is real tool output; none is hand-written. Hand-edited
failure-path fixtures for individual work items are added separately and
labelled `synthetic` per §11.4 when those work items are implemented.

## robot_help/

`java -jar Evaluation/.tools/robot-1.9.10.jar <command> --help` for `report`,
`template`, `diff`, `reason`, `reduce`. Confirms the flags named in the plan;
findings are recorded in `validation/config/tools.yaml` under
`robot_commands`.

## robot_report_queries/

Every `report_queries/*.rq` file extracted directly from the jar
(`unzip -j robot-1.9.10.jar 'report_queries/*.rq'`). This is the authoritative,
tool-provided source for the ROBOT report check catalogue used to build
`validation/config/robot_report_classification.yaml` — not documentation, not
memory. Each file's header comment (`# Problem: ...`) is the cited rationale
for that check's classification.

## robot_default_report_profile.txt

`report_profile.txt` extracted directly from the jar. One `LEVEL<TAB>check`
line per check enabled in ROBOT's default OBO profile (32 of the 33 queries
above; `multiple_asserted_superclasses` has a query file but is not wired into
the default profile and so cannot fire under the invocation this study uses).

## robot_capture_s01-c001/

Generated from the real baseline artefact
`Evaluation/validation/outputs/ro1/artifacts/external_tools/s01-c001/baseline/merged.owl`
(seed 1, case 1 of the existing RO1 sample; itself the output of
`robot merge` over the five pinned inputs plus `s01-c001.ttl`).

- `report.tsv` — copied from the existing baseline
  (`robot report --input merged.owl --fail-on none --output report.tsv`).
  Columns: `Level, Rule Name, Subject, Property, Value`. Used as the W1
  machine-parsed source (see the `report` finding in `tools.yaml`: the TSV
  already carries the check name per row, so YAML is not required).
- `report.yaml` — `robot report --input merged.owl --format yaml --fail-on none
  --output report.yaml`, captured once for the record.
- `pinned_merged.owl` — `robot merge` over the five pinned inputs alone
  (no generated module), used as the base ontology for the `template` and
  `reduce` probes below.
- `template_probe.tsv` / `template_probe_two_restrictions.tsv` and their
  `..._output.ttl` — `robot template --input pinned_merged.owl --prefix
  "rdl: http://rds.posccaesar.org/ontology/plm/rdl/" --template <file>
  --output <file>.ttl`. The two-restriction probe reproduces the exact
  `rdfs:subClassOf [ a owl:Restriction ; owl:onProperty ...; owl:someValuesFrom
  ...]` shape of `s01-c001.ttl` and confirms the property-must-be-a-label
  finding recorded in `tools.yaml`.
- `reduced.owl` — `robot reduce --reasoner ELK --input
  <baseline merged.owl> --output reduced.owl`.
- `diff_identical.txt` — `robot diff --left merged.owl --right merged.owl
  --output diff_identical.txt` (same file both sides): confirms the literal
  `Ontologies are identical` sentence.
- `diff_merged_vs_reasoned.txt` — `robot diff --left merged.owl --right
  reasoned.owl --output ...`: confirms exit code 0 even though the ontologies
  differ (6 added `SubClassOf(... owl:Thing)` axioms from HermiT's inferred
  ontology header).
- `diff_input_vs_reduced.txt` — `robot diff --left merged.owl --right
  reduced.owl --output ...`: `Ontologies are identical`, i.e. 0 redundant
  axioms found in this module, consistent with the W7 acceptance criterion.
- `oops_response.xml` — copied from the existing baseline's real OOPS! call
  for the same case; no new network request was made for this capture.
