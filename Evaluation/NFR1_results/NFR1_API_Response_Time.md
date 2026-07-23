# NFR1: API Response Time Benchmark — Results

**Result: 44/44 endpoints passed (<200ms median, no failed requests)** — PASS

**Overall median response time:** 5.93ms
**Requests:** 440 total | 440 succeeded | 0 failed | success rate 100.0%

| Category | Endpoint | Method | Path | Status | Median (ms) | Mean (ms) | P95 (ms) | Min (ms) | Max (ms) | Success | Failed | Result |
|----------|----------|--------|------|--------|-------------|-----------|----------|----------|----------|---------|--------|--------|
| Auth | Login | POST | `/auth/login` | 200 | 199.1 | 199.4 | 205.4 | 196.4 | 205.4 | 10 | 0 | PASS |
| Auth | Get current user | GET | `/auth/me` | 200 | 3.9 | 3.8 | 4.7 | 2.7 | 4.7 | 10 | 0 | PASS |
| Auth | List companies (public) | GET | `/auth/companies` | 200 | 2.6 | 2.6 | 3.1 | 2.3 | 3.1 | 10 | 0 | PASS |
| Auth | Refresh token | POST | `/auth/refresh` | 200 | 4.1 | 4.1 | 4.5 | 3.9 | 4.5 | 10 | 0 | PASS |
| Documents | List documents | GET | `/documents` | 200 | 4.5 | 4.6 | 5.0 | 4.1 | 5.0 | 10 | 0 | PASS |
| Documents | Get document | GET | `/documents/f3f7e2f4-d54e-4b50-a5ac-d7262a26bbd2` | 200 | 6.0 | 6.0 | 7.0 | 5.5 | 7.0 | 10 | 0 | PASS |
| Documents | Version history | GET | `/documents/f3f7e2f4-d54e-4b50-a5ac-d7262a26bbd2/versions` | 200 | 6.3 | 6.3 | 6.9 | 5.6 | 6.9 | 10 | 0 | PASS |
| Documents | Latest version | GET | `/documents/f3f7e2f4-d54e-4b50-a5ac-d7262a26bbd2/versions/latest` | 200 | 5.7 | 6.1 | 7.5 | 5.0 | 7.5 | 10 | 0 | PASS |
| Documents | Export document | GET | `/documents/f3f7e2f4-d54e-4b50-a5ac-d7262a26bbd2/export` | 200 | 4.1 | 4.2 | 5.5 | 3.6 | 5.5 | 10 | 0 | PASS |
| Ontology | Ontology status | GET | `/ontology/status` | 200 | 51.6 | 60.9 | 163.7 | 40.3 | 163.7 | 10 | 0 | PASS |
| Ontology | PCA RDL version | GET | `/ontology/pca-rdl/version` | 200 | 19.5 | 19.3 | 22.5 | 15.7 | 22.5 | 10 | 0 | PASS |
| Ontology | List PCA classes | GET | `/ontology/pca-rdl/classes` | 200 | 21.1 | 21.7 | 26.3 | 19.3 | 26.3 | 10 | 0 | PASS |
| Ontology | Qualities for class | GET | `/ontology/pca-rdl/qualities?pca_class_uri=http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585` | 200 | 13.5 | 13.9 | 16.4 | 12.7 | 16.4 | 10 | 0 | PASS |
| Ontology | Activities for class | GET | `/ontology/pca-rdl/activities?pca_class_uri=http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585` | 200 | 17.6 | 17.3 | 21.5 | 14.0 | 21.5 | 10 | 0 | PASS |
| Ontology | All qualities | GET | `/ontology/pca-rdl/all-qualities` | 200 | 22.5 | 24.1 | 30.8 | 20.0 | 30.8 | 10 | 0 | PASS |
| Ontology | All activities | GET | `/ontology/pca-rdl/all-activities` | 200 | 16.5 | 16.8 | 19.3 | 15.3 | 19.3 | 10 | 0 | PASS |
| Ontology | Named graphs | GET | `/ontology/named-graphs` | 200 | 108.9 | 104.9 | 120.3 | 83.6 | 120.3 | 10 | 0 | PASS |
| Ontology | Custom graph status | GET | `/ontology/custom-status?named_graph=http://arrowmapper/custom-mappings/centrifugal-pump` | 200 | 37.3 | 37.2 | 41.4 | 31.9 | 41.4 | 10 | 0 | PASS |
| Ontology | Mapped classes | GET | `/ontology/mapped-classes` | 200 | 23.4 | 23.9 | 26.0 | 23.0 | 26.0 | 10 | 0 | PASS |
| Ontology | Mapped classes + labels | GET | `/ontology/mapped-classes-with-labels` | 200 | 24.5 | 25.1 | 27.5 | 23.0 | 27.5 | 10 | 0 | PASS |
| Ontology | Class mappings | GET | `/ontology/class-mappings?class_uri=http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585` | 200 | 29.5 | 30.6 | 38.3 | 26.6 | 38.3 | 10 | 0 | PASS |
| Ontology | Ontology files list | GET | `/ontology/files` | 200 | 6.3 | 6.3 | 8.1 | 4.8 | 8.1 | 10 | 0 | PASS |
| Mappings | Get mappings | GET | `/mappings/0c166685-f3bd-407a-ac38-12690761aa1b` | 200 | 6.0 | 6.4 | 8.4 | 5.1 | 8.4 | 10 | 0 | PASS |
| Mappings | Validate inline | POST | `/mappings/0c166685-f3bd-407a-ac38-12690761aa1b/validate-inline` | 200 | 3.9 | 4.2 | 6.2 | 3.6 | 6.2 | 10 | 0 | PASS |
| Validation | Full validation (empty) | POST | `/validation/validate` | 200 | 6.0 | 6.0 | 7.5 | 3.9 | 7.5 | 10 | 0 | PASS |
| Validation | OWL domain/range | POST | `/validation/owl/domain-range` | 200 | 5.2 | 5.2 | 6.6 | 3.6 | 6.6 | 10 | 0 | PASS |
| Validation | OWL IRI validation | POST | `/validation/owl/iri-validation` | 200 | 4.1 | 4.2 | 5.4 | 3.5 | 5.4 | 10 | 0 | PASS |
| Validation | SHACL completeness | POST | `/validation/shacl/completeness` | 200 | 5.2 | 4.9 | 5.9 | 4.0 | 5.9 | 10 | 0 | PASS |
| Comparison | Comparison overview | GET | `/comparison/?company_ids=b721e1b4-c13d-46fe-b3a5-0ba3ff524085` | 200 | 6.9 | 7.4 | 11.7 | 6.1 | 11.7 | 10 | 0 | PASS |
| Comparison | My company classes | GET | `/comparison/my-classes` | 200 | 5.4 | 5.5 | 6.7 | 4.7 | 6.7 | 10 | 0 | PASS |
| Comparison | Class versions | GET | `/comparison/class-versions?class_uri=http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585&company_id=b721e1b4-c13d-46fe-b3a5-0ba3ff524085` | 200 | 5.3 | 5.5 | 6.7 | 4.4 | 6.7 | 10 | 0 | PASS |
| Comparison | Export CSV | GET | `/comparison/export?company_ids=b721e1b4-c13d-46fe-b3a5-0ba3ff524085` | 200 | 13.3 | 13.3 | 14.6 | 11.6 | 14.6 | 10 | 0 | PASS |
| Sections | Get sections | GET | `/sections/f3f7e2f4-d54e-4b50-a5ac-d7262a26bbd2` | 200 | 4.5 | 4.9 | 7.2 | 4.1 | 7.2 | 10 | 0 | PASS |
| Companies | List companies | GET | `/companies/` | 200 | 4.5 | 4.9 | 6.0 | 4.2 | 6.0 | 10 | 0 | PASS |
| Companies | Get company | GET | `/companies/b721e1b4-c13d-46fe-b3a5-0ba3ff524085` | 200 | 4.5 | 4.5 | 5.1 | 3.5 | 5.1 | 10 | 0 | PASS |
| Users | List users | GET | `/users/` | 200 | 8.5 | 8.5 | 11.0 | 6.9 | 11.0 | 10 | 0 | PASS |
| Export | Semantic contract | GET | `/export/semantic-contract/0c166685-f3bd-407a-ac38-12690761aa1b` | 200 | 5.9 | 5.7 | 6.7 | 4.5 | 6.7 | 10 | 0 | PASS |
| Audit | Audit logs | GET | `/audit/` | 200 | 13.3 | 13.0 | 15.4 | 10.4 | 15.4 | 10 | 0 | PASS |
| Audit | Audit actions | GET | `/audit/actions` | 200 | 3.4 | 3.6 | 4.4 | 2.9 | 4.4 | 10 | 0 | PASS |
| Audit | Audit types | GET | `/audit/types` | 200 | 3.6 | 3.8 | 6.0 | 3.0 | 6.0 | 10 | 0 | PASS |
| Audit | Audit users | GET | `/audit/users` | 200 | 5.1 | 5.1 | 6.1 | 4.2 | 6.1 | 10 | 0 | PASS |
| Reviews | Review queue | GET | `/reviews/queue` | 200 | 4.7 | 4.7 | 5.9 | 4.0 | 5.9 | 10 | 0 | PASS |
| Infrastructure | Root | GET | `/` | 200 | 1.4 | 1.5 | 2.3 | 1.2 | 2.3 | 10 | 0 | PASS |
| Infrastructure | Health check | GET | `/health` | 200 | 1.3 | 1.4 | 1.7 | 1.2 | 1.7 | 10 | 0 | PASS |
