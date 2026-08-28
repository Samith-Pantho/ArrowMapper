# Guided Mapping Workflow Evaluation — Results

**Result: PASS**

> 58 interactions and 36 API calls produced a validated, saved mapping drawn from a vocabulary of 48 quality terms and 21 activity terms that the user never had to look up.

## Steps

| Step | Duration (s) | Interactions | API calls | Result |
|---|---:|---:|---:|---|
| login | 1.347 | 3 | 1 | PASS |
| create_document | 0.488 | 3 | 2 | PASS |
| open_editor | 0.168 | 0 | 4 | PASS |
| load_classes | 0.198 | 1 | 0 | PASS |
| select_class | 0.732 | 2 | 1 | PASS |
| fill_qualities | 11.112 | 24 | 11 | PASS |
| fill_activities | 6.745 | 19 | 10 | PASS |
| validate | 1.158 | 1 | 1 | PASS |
| save | 1.790 | 2 | 2 | PASS |
| cache_revisit | 3.043 | 3 | 4 | PASS |

**Totals:** 26.78s | 58 interactions | 36 API calls

### API calls by endpoint

| Endpoint | Calls |
|---|---:|
| `/api/v1/validation/536d422d-8528-4eb5-b8e7-3d0dd5c64875/validate-inline` | 21 |
| `/api/v1/documents/536d422d-8528-4eb5-b8e7-3d0dd5c64875/versions` | 4 |
| `/api/v1/documents` | 3 |
| `/api/v1/documents/536d422d-8528-4eb5-b8e7-3d0dd5c64875` | 2 |
| `/api/v1/documents/536d422d-8528-4eb5-b8e7-3d0dd5c64875/versions/latest` | 2 |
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

