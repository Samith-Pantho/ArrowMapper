# NFR1: API Response Time Benchmark — Results

**Result: 45/45 endpoints passed (<200ms median, no failed requests)** — PASS

**Overall median response time:** 8.35ms
**Requests:** 450 total | 450 succeeded | 0 failed | success rate 100.0%

| Category | Endpoint | Method | Path | Status | Median (ms) | Mean (ms) | P95 (ms) | Min (ms) | Max (ms) | Success | Failed | Result |
|----------|----------|--------|------|--------|-------------|-----------|----------|----------|----------|---------|--------|--------|
| Auth | Login | POST | `/auth/login` | 200 | 193.1 | 194.3 | 206.7 | 191.4 | 206.7 | 10 | 0 | PASS |
| Auth | Signup | POST | `/auth/signup` | 200 | 194.6 | 195.5 | 206.3 | 192.4 | 206.3 | 10 | 0 | PASS |
| Auth | List companies (public) | GET | `/auth/companies` | 200 | 5.6 | 5.8 | 6.4 | 5.4 | 6.4 | 10 | 0 | PASS |
| Auth | Refresh token | POST | `/auth/refresh` | 200 | 4.0 | 4.0 | 4.6 | 3.6 | 4.6 | 10 | 0 | PASS |
| Auth | Logout | POST | `/auth/logout` | 200 | 4.5 | 4.9 | 6.5 | 4.1 | 6.5 | 10 | 0 | PASS |
| Documents | Create document | POST | `/documents` | 200 | 13.8 | 14.3 | 18.0 | 12.4 | 18.0 | 10 | 0 | PASS |
| Documents | List documents | GET | `/documents` | 200 | 23.2 | 25.7 | 32.5 | 19.6 | 32.5 | 10 | 0 | PASS |
| Documents | Get document | GET | `/documents/84e65512-3ac3-43bf-ae86-41dcb1601538` | 200 | 5.2 | 5.2 | 6.1 | 4.4 | 6.1 | 10 | 0 | PASS |
| Documents | Save document version | PUT | `/documents/84e65512-3ac3-43bf-ae86-41dcb1601538/versions` | 200 | 12.9 | 13.2 | 16.2 | 12.3 | 16.2 | 10 | 0 | PASS |
| Documents | Version history | GET | `/documents/84e65512-3ac3-43bf-ae86-41dcb1601538/versions` | 200 | 15.0 | 15.2 | 16.1 | 14.4 | 16.1 | 10 | 0 | PASS |
| Documents | Latest version | GET | `/documents/84e65512-3ac3-43bf-ae86-41dcb1601538/versions/latest` | 200 | 5.7 | 5.8 | 7.4 | 4.8 | 7.4 | 10 | 0 | PASS |
| Documents | Specific version | GET | `/documents/84e65512-3ac3-43bf-ae86-41dcb1601538/versions/dc982882-3d4c-4d09-993c-5abb947933a7` | 200 | 5.1 | 5.1 | 5.8 | 4.8 | 5.8 | 10 | 0 | PASS |
| Documents | Export document | GET | `/documents/84e65512-3ac3-43bf-ae86-41dcb1601538/export` | 200 | 4.7 | 4.6 | 5.4 | 3.6 | 5.4 | 10 | 0 | PASS |
| Documents | Delete document | DELETE | `/documents/84e65512-3ac3-43bf-ae86-41dcb1601538` | 200 | 7.9 | 8.5 | 11.7 | 7.1 | 11.7 | 10 | 0 | PASS |
| Ontology | Ontology status | GET | `/ontology/status` | 200 | 39.4 | 38.7 | 42.7 | 34.4 | 42.7 | 10 | 0 | PASS |
| Ontology | List PCA classes | GET | `/ontology/pca-rdl/classes` | 200 | 18.0 | 18.5 | 21.0 | 17.3 | 21.0 | 10 | 0 | PASS |
| Ontology | All qualities | GET | `/ontology/pca-rdl/all-qualities` | 200 | 16.7 | 17.1 | 21.2 | 15.9 | 21.2 | 10 | 0 | PASS |
| Ontology | All activities | GET | `/ontology/pca-rdl/all-activities` | 200 | 12.0 | 12.5 | 14.6 | 11.3 | 14.6 | 10 | 0 | PASS |
| Ontology | Named graphs | GET | `/ontology/named-graphs` | 200 | 76.0 | 78.7 | 112.6 | 70.9 | 112.6 | 10 | 0 | PASS |
| Ontology | Custom graph status | GET | `/ontology/custom-status?named_graph=http://arrowmapper/custom-mappings/centrifugal-pump` | 200 | 16.1 | 17.4 | 23.5 | 13.6 | 23.5 | 10 | 0 | PASS |
| Ontology | Mapped classes | GET | `/ontology/mapped-classes` | 200 | 16.6 | 16.9 | 19.2 | 15.1 | 19.2 | 10 | 0 | PASS |
| Ontology | Mapped classes + labels | GET | `/ontology/mapped-classes-with-labels` | 200 | 17.9 | 21.2 | 32.2 | 16.1 | 32.2 | 10 | 0 | PASS |
| Ontology | Class mappings | GET | `/ontology/class-mappings?class_uri=http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585` | 200 | 22.8 | 23.9 | 30.5 | 20.8 | 30.5 | 10 | 0 | PASS |
| Ontology | Generate ontology TTL | POST | `/ontology/generate` | 200 | 10.4 | 11.5 | 22.6 | 8.7 | 22.6 | 10 | 0 | PASS |
| Ontology | Ontology files list | GET | `/ontology/files` | 200 | 5.2 | 5.6 | 9.0 | 4.5 | 9.0 | 10 | 0 | PASS |
| Ontology | Download ontology file | GET | `/ontology/download/d1b8fa67-3ac5-48b6-a369-6a4b8591b960` | 200 | 8.3 | 8.3 | 9.4 | 7.2 | 9.4 | 10 | 0 | PASS |
| Validation | Validate inline | POST | `/validation/dc982882-3d4c-4d09-993c-5abb947933a7/validate-inline` | 200 | 3.2 | 3.4 | 4.1 | 3.0 | 4.1 | 10 | 0 | PASS |
| Validation | Full validation (empty) | POST | `/validation/validate` | 200 | 3.7 | 3.7 | 4.4 | 3.0 | 4.4 | 10 | 0 | PASS |
| Comparison | My company classes | GET | `/comparison/my-classes` | 200 | 4.5 | 4.7 | 5.8 | 4.3 | 5.8 | 10 | 0 | PASS |
| Comparison | Class versions | GET | `/comparison/class-versions?class_uri=http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585&company_id=ad8990ad-3013-4861-af71-16d7816308c1` | 200 | 4.2 | 4.3 | 4.9 | 3.9 | 4.9 | 10 | 0 | PASS |
| Comparison | Version class data | GET | `/comparison/version-class-data?version_id=dc982882-3d4c-4d09-993c-5abb947933a7&class_uri=http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585` | 200 | 4.3 | 4.4 | 5.0 | 4.1 | 5.0 | 10 | 0 | PASS |
| Comparison | Export CSV | POST | `/comparison/export` | 200 | 4.2 | 4.2 | 4.8 | 3.6 | 4.8 | 10 | 0 | PASS |
| Companies | Create company | POST | `/companies/` | 201 | 9.7 | 9.8 | 10.8 | 8.7 | 10.8 | 10 | 0 | PASS |
| Companies | List companies | GET | `/companies/` | 200 | 6.0 | 6.0 | 6.8 | 5.4 | 6.8 | 10 | 0 | PASS |
| Companies | Get company | GET | `/companies/ad8990ad-3013-4861-af71-16d7816308c1` | 200 | 3.9 | 3.9 | 4.4 | 3.5 | 4.4 | 10 | 0 | PASS |
| Companies | Update company | PUT | `/companies/ad8990ad-3013-4861-af71-16d7816308c1` | 200 | 9.6 | 9.6 | 10.7 | 8.7 | 10.7 | 10 | 0 | PASS |
| Companies | Delete company | DELETE | `/companies/ad8990ad-3013-4861-af71-16d7816308c1` | 204 | 10.6 | 10.7 | 13.7 | 8.8 | 13.7 | 10 | 0 | PASS |
| Users | List users | GET | `/users/` | 200 | 8.3 | 8.5 | 11.0 | 7.5 | 11.0 | 10 | 0 | PASS |
| Users | Update user role | PATCH | `/users/9548cf8c-5d9f-4f10-b9c4-08fa81887c5f/role` | 200 | 10.0 | 10.0 | 10.7 | 9.3 | 10.7 | 10 | 0 | PASS |
| Audit | Audit logs | GET | `/audit/` | 200 | 8.7 | 8.6 | 9.7 | 7.6 | 9.7 | 10 | 0 | PASS |
| Audit | Audit actions | GET | `/audit/actions` | 200 | 3.2 | 3.3 | 4.2 | 2.7 | 4.2 | 10 | 0 | PASS |
| Audit | Audit types | GET | `/audit/types` | 200 | 3.3 | 3.4 | 4.1 | 2.9 | 4.1 | 10 | 0 | PASS |
| Audit | Audit users | GET | `/audit/users` | 200 | 11.5 | 16.0 | 53.3 | 9.7 | 53.3 | 10 | 0 | PASS |
| Infrastructure | Root | GET | `/` | 200 | 1.7 | 1.7 | 1.9 | 1.5 | 1.9 | 10 | 0 | PASS |
| Infrastructure | Health check | GET | `/health` | 200 | 1.6 | 1.7 | 2.4 | 1.4 | 2.4 | 10 | 0 | PASS |
