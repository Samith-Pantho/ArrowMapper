# Guided Mapping Workflow Evaluation — Results

**Result: PASS**

> 58 interactions and 36 API calls produced a validated, saved mapping drawn from a vocabulary of 48 quality terms and 21 activity terms that the user never had to look up.

## Steps

| Step | Duration (s) | Interactions | API calls | Result |
|---|---:|---:|---:|---|
| login | 1.133 | 3 | 1 | PASS |
| create_document | 0.414 | 3 | 2 | PASS |
| open_editor | 0.112 | 0 | 4 | PASS |
| load_classes | 0.115 | 1 | 0 | PASS |
| select_class | 0.457 | 2 | 1 | PASS |
| fill_qualities | 6.098 | 24 | 11 | PASS |
| fill_activities | 3.538 | 19 | 10 | PASS |
| validate | 0.558 | 1 | 1 | PASS |
| save | 0.695 | 2 | 2 | PASS |
| cache_revisit | 0.912 | 3 | 4 | PASS |

**Totals:** 14.03s | 58 interactions | 36 API calls

### API calls by endpoint

| Endpoint | Calls |
|---|---:|
| `/api/v1/validation/4501b631-415b-4c08-b740-aaaf9f80f2d3/validate-inline` | 21 |
| `/api/v1/documents/4501b631-415b-4c08-b740-aaaf9f80f2d3/versions` | 4 |
| `/api/v1/documents` | 3 |
| `/api/v1/documents/4501b631-415b-4c08-b740-aaaf9f80f2d3` | 2 |
| `/api/v1/documents/4501b631-415b-4c08-b740-aaaf9f80f2d3/versions/latest` | 2 |
| `/api/v1/auth/login` | 1 |
| `/api/v1/ontology/mapped-classes-with-labels` | 1 |
| `/api/v1/ontology/class-mappings` | 1 |
| `/api/v1/validation/validate` | 1 |

## Coverage

- PCA RDL classes offered by the picker: 1
- Quality terms offered for 'Centrifugal Pump': 48
- Activity terms offered for 'Centrifugal Pump': 21
- Qualities mapped: 3
- Activities mapped: 3 (of which 1 custom)

## Cache (useOntologyCache)

- Ontology requests on first visit (load_classes + select_class): 1
- Ontology requests on revisit: 0
- Cache hit on revisit: yes

## Validation

- Verdict: **warning**

| Layer | Status | Violations |
|---|---|---:|
| completeness | warning | 7 |
| iri_syntax | pass | 0 |
| term_existence | pass | 0 |
| applicability | pass | 0 |

![Per-step duration](step_durations.png)

