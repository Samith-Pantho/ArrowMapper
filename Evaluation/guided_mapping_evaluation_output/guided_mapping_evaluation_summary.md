# Guided Mapping Workflow Evaluation — Results

**Result: PASS**

> 58 interactions and 36 API calls produced a validated, saved mapping drawn from a vocabulary of 48 quality terms and 21 activity terms that the user never had to look up.

## Steps

| Step | Duration (s) | Interactions | API calls | Result |
|---|---:|---:|---:|---|
| login | 2.107 | 3 | 1 | PASS |
| create_document | 0.811 | 3 | 2 | PASS |
| open_editor | 0.283 | 0 | 4 | PASS |
| load_classes | 0.177 | 1 | 0 | PASS |
| select_class | 1.030 | 2 | 1 | PASS |
| fill_qualities | 12.789 | 24 | 11 | PASS |
| fill_activities | 3.944 | 19 | 10 | PASS |
| validate | 0.675 | 1 | 1 | PASS |
| save | 0.866 | 2 | 2 | PASS |
| cache_revisit | 1.207 | 3 | 4 | PASS |

**Totals:** 23.89s | 58 interactions | 36 API calls

### API calls by endpoint

| Endpoint | Calls |
|---|---:|
| `/api/v1/validation/3c0aad56-c81c-47b0-8339-4e942d75203c/validate-inline` | 21 |
| `/api/v1/documents/3c0aad56-c81c-47b0-8339-4e942d75203c/versions` | 4 |
| `/api/v1/documents` | 3 |
| `/api/v1/documents/3c0aad56-c81c-47b0-8339-4e942d75203c` | 2 |
| `/api/v1/documents/3c0aad56-c81c-47b0-8339-4e942d75203c/versions/latest` | 2 |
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
| owl | pass | 0 |
| shacl | warning | 7 |
| uri | pass | 0 |
| domain_range | pass | 0 |

![Per-step duration](step_durations.png)

