# NFR1: API Response Time Benchmark — Results

**Result: 45/45 endpoints passed (<200ms median, no failed requests)** — PASS

**Overall median response time:** 7.04ms
**Requests:** 450 total | 450 succeeded | 0 failed | success rate 100.0%

| Category | Endpoint | Method | Path | Status | Median (ms) | Mean (ms) | P95 (ms) | Min (ms) | Max (ms) | Success | Failed | Result |
|----------|----------|--------|------|--------|-------------|-----------|----------|----------|----------|---------|--------|--------|
| Auth | Login | POST | `/auth/login` | 200 | 191.9 | 193.3 | 204.5 | 190.8 | 204.5 | 10 | 0 | PASS |
| Auth | Signup | POST | `/auth/signup` | 200 | 192.5 | 191.9 | 197.3 | 185.4 | 197.3 | 10 | 0 | PASS |
| Auth | List companies (public) | GET | `/auth/companies` | 200 | 5.5 | 5.6 | 7.1 | 5.0 | 7.1 | 10 | 0 | PASS |
| Auth | Refresh token | POST | `/auth/refresh` | 200 | 3.8 | 3.8 | 4.1 | 3.4 | 4.1 | 10 | 0 | PASS |
| Auth | Logout | POST | `/auth/logout` | 200 | 4.3 | 4.5 | 6.0 | 4.1 | 6.0 | 10 | 0 | PASS |
| Documents | Create document | POST | `/documents` | 200 | 12.2 | 12.2 | 13.6 | 11.3 | 13.6 | 10 | 0 | PASS |
| Documents | List documents | GET | `/documents` | 200 | 19.9 | 19.8 | 20.8 | 18.4 | 20.8 | 10 | 0 | PASS |
| Documents | Get document | GET | `/documents/84e65512-3ac3-43bf-ae86-41dcb1601538` | 200 | 4.5 | 4.6 | 5.4 | 4.1 | 5.4 | 10 | 0 | PASS |
| Documents | Save document version | PUT | `/documents/84e65512-3ac3-43bf-ae86-41dcb1601538/versions` | 200 | 13.3 | 14.3 | 23.8 | 12.0 | 23.8 | 10 | 0 | PASS |
| Documents | Version history | GET | `/documents/84e65512-3ac3-43bf-ae86-41dcb1601538/versions` | 200 | 13.2 | 13.2 | 13.5 | 12.8 | 13.5 | 10 | 0 | PASS |
| Documents | Latest version | GET | `/documents/84e65512-3ac3-43bf-ae86-41dcb1601538/versions/latest` | 200 | 5.7 | 5.7 | 6.6 | 4.7 | 6.6 | 10 | 0 | PASS |
| Documents | Specific version | GET | `/documents/84e65512-3ac3-43bf-ae86-41dcb1601538/versions/5c6a3b9a-6c77-4343-bd47-88d3d98263c9` | 200 | 4.7 | 4.7 | 5.4 | 4.2 | 5.4 | 10 | 0 | PASS |
| Documents | Export document | GET | `/documents/84e65512-3ac3-43bf-ae86-41dcb1601538/export` | 200 | 3.8 | 3.9 | 4.4 | 3.5 | 4.4 | 10 | 0 | PASS |
| Documents | Delete document | DELETE | `/documents/84e65512-3ac3-43bf-ae86-41dcb1601538` | 200 | 7.5 | 7.7 | 8.9 | 6.9 | 8.9 | 10 | 0 | PASS |
| Ontology | Ontology status | GET | `/ontology/status` | 200 | 37.8 | 37.6 | 40.9 | 33.4 | 40.9 | 10 | 0 | PASS |
| Ontology | List PCA classes | GET | `/ontology/pca-rdl/classes` | 200 | 17.8 | 18.1 | 20.3 | 17.3 | 20.3 | 10 | 0 | PASS |
| Ontology | All qualities | GET | `/ontology/pca-rdl/all-qualities` | 200 | 16.7 | 17.2 | 21.5 | 16.2 | 21.5 | 10 | 0 | PASS |
| Ontology | All activities | GET | `/ontology/pca-rdl/all-activities` | 200 | 13.5 | 13.6 | 15.1 | 12.0 | 15.1 | 10 | 0 | PASS |
| Ontology | Named graphs | GET | `/ontology/named-graphs` | 200 | 71.0 | 72.8 | 82.8 | 68.3 | 82.8 | 10 | 0 | PASS |
| Ontology | Custom graph status | GET | `/ontology/custom-status?named_graph=http://arrowmapper/custom-mappings/centrifugal-pump` | 200 | 29.9 | 29.9 | 34.5 | 27.0 | 34.5 | 10 | 0 | PASS |
| Ontology | Mapped classes | GET | `/ontology/mapped-classes` | 200 | 21.4 | 21.6 | 23.6 | 20.3 | 23.6 | 10 | 0 | PASS |
| Ontology | Mapped classes + labels | GET | `/ontology/mapped-classes-with-labels` | 200 | 22.0 | 22.9 | 29.6 | 20.6 | 29.6 | 10 | 0 | PASS |
| Ontology | Class mappings | GET | `/ontology/class-mappings?class_uri=http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585` | 200 | 20.0 | 20.9 | 25.0 | 19.1 | 25.0 | 10 | 0 | PASS |
| Ontology | Generate ontology TTL | POST | `/ontology/generate` | 200 | 7.8 | 9.1 | 21.7 | 7.1 | 21.7 | 10 | 0 | PASS |
| Ontology | Ontology files list | GET | `/ontology/files` | 200 | 4.0 | 4.5 | 7.5 | 3.7 | 7.5 | 10 | 0 | PASS |
| Ontology | Download ontology file | GET | `/ontology/download/6a3bc482-1b31-4359-b23a-661cc04f4a8d` | 200 | 6.2 | 6.3 | 7.3 | 5.7 | 7.3 | 10 | 0 | PASS |
| Validation | Validate inline | POST | `/validation/5c6a3b9a-6c77-4343-bd47-88d3d98263c9/validate-inline` | 200 | 2.7 | 2.7 | 3.0 | 2.5 | 3.0 | 10 | 0 | PASS |
| Validation | Full validation (empty) | POST | `/validation/validate` | 200 | 2.6 | 2.6 | 2.7 | 2.5 | 2.7 | 10 | 0 | PASS |
| Comparison | My company classes | GET | `/comparison/my-classes` | 200 | 4.1 | 4.1 | 4.7 | 3.5 | 4.7 | 10 | 0 | PASS |
| Comparison | Class versions | GET | `/comparison/class-versions?class_uri=http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585&company_id=0500368c-50d1-401d-9690-ba9c50f80f55` | 200 | 3.6 | 3.7 | 4.5 | 3.5 | 4.5 | 10 | 0 | PASS |
| Comparison | Version class data | GET | `/comparison/version-class-data?version_id=5c6a3b9a-6c77-4343-bd47-88d3d98263c9&class_uri=http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585` | 200 | 3.6 | 3.7 | 4.2 | 3.5 | 4.2 | 10 | 0 | PASS |
| Comparison | Export CSV | POST | `/comparison/export` | 200 | 3.3 | 3.3 | 3.7 | 3.0 | 3.7 | 10 | 0 | PASS |
| Companies | Create company | POST | `/companies/` | 201 | 8.5 | 8.1 | 9.7 | 6.6 | 9.7 | 10 | 0 | PASS |
| Companies | List companies | GET | `/companies/` | 200 | 5.1 | 5.1 | 5.6 | 4.7 | 5.6 | 10 | 0 | PASS |
| Companies | Get company | GET | `/companies/0500368c-50d1-401d-9690-ba9c50f80f55` | 200 | 3.2 | 3.2 | 3.6 | 3.0 | 3.6 | 10 | 0 | PASS |
| Companies | Update company | PUT | `/companies/0500368c-50d1-401d-9690-ba9c50f80f55` | 200 | 8.2 | 8.3 | 9.5 | 7.2 | 9.5 | 10 | 0 | PASS |
| Companies | Delete company | DELETE | `/companies/0500368c-50d1-401d-9690-ba9c50f80f55` | 204 | 8.4 | 8.5 | 10.5 | 7.3 | 10.5 | 10 | 0 | PASS |
| Users | List users | GET | `/users/` | 200 | 6.5 | 6.6 | 7.5 | 6.0 | 7.5 | 10 | 0 | PASS |
| Users | Update user role | PATCH | `/users/41994d23-52d4-4cbb-8166-2918e6454f47/role` | 200 | 7.1 | 7.3 | 8.9 | 6.5 | 8.9 | 10 | 0 | PASS |
| Audit | Audit logs | GET | `/audit/` | 200 | 7.0 | 7.0 | 7.6 | 6.3 | 7.6 | 10 | 0 | PASS |
| Audit | Audit actions | GET | `/audit/actions` | 200 | 2.6 | 2.7 | 3.3 | 2.5 | 3.3 | 10 | 0 | PASS |
| Audit | Audit types | GET | `/audit/types` | 200 | 2.5 | 2.5 | 2.9 | 2.3 | 2.9 | 10 | 0 | PASS |
| Audit | Audit users | GET | `/audit/users` | 200 | 9.2 | 12.0 | 37.0 | 8.8 | 37.0 | 10 | 0 | PASS |
| Infrastructure | Root | GET | `/` | 200 | 1.2 | 1.2 | 1.5 | 1.1 | 1.5 | 10 | 0 | PASS |
| Infrastructure | Health check | GET | `/health` | 200 | 1.2 | 1.2 | 1.5 | 1.2 | 1.5 | 10 | 0 | PASS |
