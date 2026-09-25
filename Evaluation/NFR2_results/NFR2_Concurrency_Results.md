# NFR2: API Concurrency Benchmark — Results

**Result: 44/44 endpoints passed (zero failed requests at 30 concurrent users)** — PASS

**Concurrent users per endpoint:** 30
**Requests:** 1320 total | 1320 succeeded | 0 failed | success rate 100.0%

| Category | Endpoint | Method | Req/s | Mean (ms) | Median (ms) | P95 (ms) | Success | Failed | Result |
|----------|----------|--------|-------|-----------|-------------|----------|---------|--------|--------|
| Auth | Login | POST `/auth/login` | 4.7 | 3318.1 | 3290.1 | 6140.0 | 30 | 0 | PASS |
| Auth | Signup | POST `/auth/signup` | 4.7 | 3362.5 | 3285.7 | 6143.6 | 30 | 0 | PASS |
| Auth | List companies (public) | GET `/auth/companies` | 462.05 | 24.5 | 24.5 | 34.3 | 30 | 0 | PASS |
| Auth | Refresh token | POST `/auth/refresh` | 266.95 | 47.3 | 48.5 | 75.7 | 30 | 0 | PASS |
| Auth | Logout | POST `/auth/logout` | 209.05 | 64.5 | 65.2 | 108.9 | 30 | 0 | PASS |
| Documents | Create document | POST `/documents` | 73.57 | 207.2 | 205.9 | 365.7 | 30 | 0 | PASS |
| Documents | List documents | GET `/documents` | 182.93 | 72.9 | 69.6 | 129.4 | 30 | 0 | PASS |
| Documents | Get document | GET `/documents/a2bb5a52-5a94-4242-be17-fff3561d03ce` | 199.61 | 67.4 | 68.6 | 117.9 | 30 | 0 | PASS |
| Documents | Save document version | PUT `/documents/a2bb5a52-5a94-4242-be17-fff3561d03ce/versions` | 77.65 | 191.7 | 185.1 | 343.4 | 30 | 0 | PASS |
| Documents | Version history | GET `/documents/a2bb5a52-5a94-4242-be17-fff3561d03ce/versions` | 181.57 | 74.7 | 73.8 | 128.9 | 30 | 0 | PASS |
| Documents | Latest version | GET `/documents/a2bb5a52-5a94-4242-be17-fff3561d03ce/versions/latest` | 138.62 | 102.4 | 102.5 | 179.1 | 30 | 0 | PASS |
| Documents | Specific version | GET `/documents/a2bb5a52-5a94-4242-be17-fff3561d03ce/versions/b3aaebd6-8406-4e8e-8350-244ade89884e` | 135.37 | 102.3 | 99.3 | 186.4 | 30 | 0 | PASS |
| Documents | Export document | GET `/documents/a2bb5a52-5a94-4242-be17-fff3561d03ce/export` | 137.16 | 96.5 | 92.7 | 175.6 | 30 | 0 | PASS |
| Documents | Delete document | DELETE `/documents/a2bb5a52-5a94-4242-be17-fff3561d03ce` | 40.86 | 352.4 | 359.4 | 417.8 | 30 | 0 | PASS |
| Ontology | Ontology status | GET `/ontology/status` | 27.99 | 999.5 | 1016.7 | 1036.5 | 30 | 0 | PASS |
| Ontology | List PCA classes | GET `/ontology/pca-rdl/classes` | 60.83 | 356.2 | 387.3 | 449.9 | 30 | 0 | PASS |
| Ontology | All qualities | GET `/ontology/pca-rdl/all-qualities` | 68.07 | 313.5 | 344.9 | 405.6 | 30 | 0 | PASS |
| Ontology | All activities | GET `/ontology/pca-rdl/all-activities` | 92.57 | 239.7 | 268.9 | 287.0 | 30 | 0 | PASS |
| Ontology | Named graphs | GET `/ontology/named-graphs` | 33.93 | 845.0 | 839.7 | 870.0 | 30 | 0 | PASS |
| Ontology | Custom graph status | GET `/ontology/custom-status?named_graph=http://arrowmapper/custom-mappings/centrifugal-pump` | 89.04 | 261.5 | 286.4 | 303.4 | 30 | 0 | PASS |
| Ontology | Mapped classes | GET `/ontology/mapped-classes` | 69.61 | 280.9 | 296.3 | 385.2 | 30 | 0 | PASS |
| Ontology | Mapped classes + labels | GET `/ontology/mapped-classes-with-labels` | 72.67 | 289.2 | 310.5 | 363.9 | 30 | 0 | PASS |
| Ontology | Class mappings | GET `/ontology/class-mappings?class_uri=http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585` | 47.89 | 547.4 | 571.3 | 590.8 | 30 | 0 | PASS |
| Ontology | Generate ontology TTL | POST `/ontology/generate` | 88.35 | 182.7 | 193.2 | 290.6 | 30 | 0 | PASS |
| Ontology | Ontology files list | GET `/ontology/files` | 225.7 | 60.3 | 61.2 | 96.1 | 30 | 0 | PASS |
| Validation | Validate inline | POST `/validation/b3aaebd6-8406-4e8e-8350-244ade89884e/validate-inline` | 350.98 | 32.4 | 31.7 | 46.1 | 30 | 0 | PASS |
| Validation | Full validation (empty) | POST `/validation/validate` | 354.37 | 30.3 | 31.4 | 43.4 | 30 | 0 | PASS |
| Comparison | My company classes | GET `/comparison/my-classes` | 213.5 | 57.0 | 60.1 | 96.3 | 30 | 0 | PASS |
| Comparison | Class versions | GET `/comparison/class-versions?class_uri=http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585&company_id=824fdc45-2c14-4a74-9bda-6cc8d4bcc318` | 252.72 | 48.5 | 47.4 | 78.8 | 30 | 0 | PASS |
| Comparison | Version class data | GET `/comparison/version-class-data?version_id=b3aaebd6-8406-4e8e-8350-244ade89884e&class_uri=http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585` | 242.65 | 53.1 | 52.6 | 84.1 | 30 | 0 | PASS |
| Comparison | Export CSV | POST `/comparison/export` | 269.99 | 54.7 | 58.3 | 73.6 | 30 | 0 | PASS |
| Companies | Create company | POST `/companies` | 115.07 | 128.7 | 124.8 | 222.5 | 30 | 0 | PASS |
| Companies | List companies | GET `/companies` | 252.73 | 48.8 | 48.0 | 78.3 | 30 | 0 | PASS |
| Companies | Get company | GET `/companies/824fdc45-2c14-4a74-9bda-6cc8d4bcc318` | 332.69 | 35.3 | 37.0 | 52.7 | 30 | 0 | PASS |
| Companies | Update company | PUT `/companies/824fdc45-2c14-4a74-9bda-6cc8d4bcc318` | 56.61 | 244.8 | 242.1 | 276.1 | 30 | 0 | PASS |
| Companies | Delete company | DELETE `/companies/824fdc45-2c14-4a74-9bda-6cc8d4bcc318` | 63.33 | 222.3 | 226.3 | 235.1 | 30 | 0 | PASS |
| Users | List users | GET `/users` | 162.08 | 85.5 | 84.6 | 151.5 | 30 | 0 | PASS |
| Users | Update user role | PATCH `/users/placeholder/role` | 4.02 | 3547.8 | 3516.1 | 6704.5 | 30 | 0 | PASS |
| Audit | Audit logs | GET `/audit` | 38.96 | 390.9 | 399.5 | 710.1 | 30 | 0 | PASS |
| Audit | Audit actions | GET `/audit/actions` | 418.96 | 25.8 | 26.1 | 38.3 | 30 | 0 | PASS |
| Audit | Audit types | GET `/audit/types` | 399.11 | 29.6 | 35.8 | 43.6 | 30 | 0 | PASS |
| Audit | Audit users | GET `/audit/users` | 221.1 | 60.7 | 66.0 | 99.5 | 30 | 0 | PASS |
| Infrastructure | Root | GET `/` | 671.53 | 11.3 | 11.2 | 16.5 | 30 | 0 | PASS |
| Infrastructure | Health check | GET `/health` | 646.84 | 12.8 | 12.5 | 20.5 | 30 | 0 | PASS |
