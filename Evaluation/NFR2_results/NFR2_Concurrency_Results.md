# NFR2: API Concurrency Benchmark — Results

**Result: 44/44 endpoints passed (zero failed requests at 30 concurrent users)** — PASS

**Concurrent users per endpoint:** 30
**Requests:** 1320 total | 1320 succeeded | 0 failed | success rate 100.0%

| Category | Endpoint | Method | Req/s | Mean (ms) | Median (ms) | P95 (ms) | Success | Failed | Result |
|----------|----------|--------|-------|-----------|-------------|----------|---------|--------|--------|
| Auth | Login | POST `/auth/login` | 4.01 | 3831.7 | 3925.7 | 7217.7 | 30 | 0 | PASS |
| Auth | Get current user | GET `/auth/me` | 222.17 | 69.0 | 68.4 | 97.6 | 30 | 0 | PASS |
| Auth | List companies (public) | GET `/auth/companies` | 316.8 | 32.3 | 33.7 | 48.5 | 30 | 0 | PASS |
| Auth | Refresh token | POST `/auth/refresh` | 142.99 | 86.7 | 81.5 | 150.4 | 30 | 0 | PASS |
| Documents | List documents | GET `/documents` | 145.97 | 92.6 | 92.7 | 151.6 | 30 | 0 | PASS |
| Documents | Get document | GET `/documents/f3f7e2f4-d54e-4b50-a5ac-d7262a26bbd2` | 119.52 | 111.6 | 113.4 | 201.4 | 30 | 0 | PASS |
| Documents | Version history | GET `/documents/f3f7e2f4-d54e-4b50-a5ac-d7262a26bbd2/versions` | 122.69 | 108.0 | 107.1 | 190.1 | 30 | 0 | PASS |
| Documents | Latest version | GET `/documents/f3f7e2f4-d54e-4b50-a5ac-d7262a26bbd2/versions/latest` | 102.72 | 137.4 | 133.4 | 213.3 | 30 | 0 | PASS |
| Documents | Export document | GET `/documents/f3f7e2f4-d54e-4b50-a5ac-d7262a26bbd2/export` | 181.45 | 69.5 | 69.5 | 119.5 | 30 | 0 | PASS |
| Ontology | Ontology status | GET `/ontology/status` | 18.07 | 1545.8 | 1587.4 | 1610.7 | 30 | 0 | PASS |
| Ontology | PCA RDL version | GET `/ontology/pca-rdl/version` | 48.53 | 439.1 | 474.4 | 557.9 | 30 | 0 | PASS |
| Ontology | List PCA classes | GET `/ontology/pca-rdl/classes` | 54.1 | 398.9 | 433.6 | 504.0 | 30 | 0 | PASS |
| Ontology | Qualities for class | GET `/ontology/pca-rdl/qualities?pca_class_uri=http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585` | 72.0 | 313.4 | 346.7 | 371.6 | 30 | 0 | PASS |
| Ontology | Activities for class | GET `/ontology/pca-rdl/activities?pca_class_uri=http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585` | 68.5 | 332.6 | 361.2 | 381.5 | 30 | 0 | PASS |
| Ontology | All qualities | GET `/ontology/pca-rdl/all-qualities` | 56.09 | 384.7 | 421.5 | 478.2 | 30 | 0 | PASS |
| Ontology | All activities | GET `/ontology/pca-rdl/all-activities` | 71.25 | 312.7 | 353.2 | 379.3 | 30 | 0 | PASS |
| Ontology | Named graphs | GET `/ontology/named-graphs` | 12.2 | 2343.3 | 2388.9 | 2417.3 | 30 | 0 | PASS |
| Ontology | Custom graph status | GET `/ontology/custom-status?named_graph=http://arrowmapper/custom-mappings/centrifugal-pump` | 24.71 | 1094.1 | 1132.7 | 1155.7 | 30 | 0 | PASS |
| Ontology | Mapped classes | GET `/ontology/mapped-classes` | 46.29 | 418.7 | 435.4 | 574.8 | 30 | 0 | PASS |
| Ontology | Mapped classes + labels | GET `/ontology/mapped-classes-with-labels` | 44.92 | 419.2 | 411.3 | 602.1 | 30 | 0 | PASS |
| Ontology | Class mappings | GET `/ontology/class-mappings?class_uri=http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585` | 35.17 | 739.6 | 773.7 | 794.9 | 30 | 0 | PASS |
| Ontology | Ontology files list | GET `/ontology/files` | 103.3 | 151.7 | 157.3 | 229.3 | 30 | 0 | PASS |
| Mappings | Get mappings | GET `/mappings/0c166685-f3bd-407a-ac38-12690761aa1b` | 130.68 | 103.5 | 105.0 | 173.1 | 30 | 0 | PASS |
| Mappings | Validate inline | POST `/mappings/0c166685-f3bd-407a-ac38-12690761aa1b/validate-inline` | 222.44 | 54.9 | 57.5 | 70.4 | 30 | 0 | PASS |
| Validation | Full validation (empty) | POST `/validation/validate` | 267.07 | 39.6 | 39.0 | 60.0 | 30 | 0 | PASS |
| Validation | OWL domain/range | POST `/validation/owl/domain-range` | 229.04 | 48.8 | 50.8 | 68.8 | 30 | 0 | PASS |
| Validation | OWL IRI validation | POST `/validation/owl/iri-validation` | 240.13 | 44.3 | 45.3 | 63.9 | 30 | 0 | PASS |
| Validation | SHACL completeness | POST `/validation/shacl/completeness` | 241.0 | 42.1 | 40.2 | 67.5 | 30 | 0 | PASS |
| Comparison | Comparison overview | GET `/comparison/?company_ids=b721e1b4-c13d-46fe-b3a5-0ba3ff524085` | 99.49 | 146.8 | 150.5 | 233.4 | 30 | 0 | PASS |
| Comparison | My company classes | GET `/comparison/my-classes` | 151.89 | 86.8 | 88.1 | 139.2 | 30 | 0 | PASS |
| Comparison | Class versions | GET `/comparison/class-versions?class_uri=http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585&company_id=b721e1b4-c13d-46fe-b3a5-0ba3ff524085` | 189.93 | 63.4 | 62.2 | 107.2 | 30 | 0 | PASS |
| Comparison | Export CSV | GET `/comparison/export?company_ids=b721e1b4-c13d-46fe-b3a5-0ba3ff524085` | 51.08 | 539.5 | 537.3 | 551.8 | 30 | 0 | PASS |
| Sections | Get sections | GET `/sections/f3f7e2f4-d54e-4b50-a5ac-d7262a26bbd2` | 150.94 | 81.2 | 80.8 | 142.5 | 30 | 0 | PASS |
| Companies | List companies | GET `/companies/` | 201.16 | 55.4 | 55.6 | 89.2 | 30 | 0 | PASS |
| Companies | Get company | GET `/companies/b721e1b4-c13d-46fe-b3a5-0ba3ff524085` | 217.82 | 53.1 | 54.1 | 86.6 | 30 | 0 | PASS |
| Users | List users | GET `/users/` | 128.26 | 107.5 | 106.7 | 180.6 | 30 | 0 | PASS |
| Export | Semantic contract | GET `/export/semantic-contract/0c166685-f3bd-407a-ac38-12690761aa1b` | 173.77 | 69.9 | 70.5 | 121.5 | 30 | 0 | PASS |
| Audit | Audit logs | GET `/audit/` | 66.2 | 228.8 | 234.2 | 389.9 | 30 | 0 | PASS |
| Audit | Audit actions | GET `/audit/actions` | 277.62 | 36.3 | 34.3 | 62.2 | 30 | 0 | PASS |
| Audit | Audit types | GET `/audit/types` | 260.77 | 34.6 | 34.8 | 50.6 | 30 | 0 | PASS |
| Audit | Audit users | GET `/audit/users` | 190.39 | 62.4 | 62.9 | 101.9 | 30 | 0 | PASS |
| Reviews | Review queue | GET `/reviews/queue` | 161.94 | 74.3 | 74.3 | 131.2 | 30 | 0 | PASS |
| Infrastructure | Root | GET `/` | 444.05 | 14.9 | 14.5 | 24.2 | 30 | 0 | PASS |
| Infrastructure | Health check | GET `/health` | 494.56 | 14.0 | 13.7 | 20.3 | 30 | 0 | PASS |
