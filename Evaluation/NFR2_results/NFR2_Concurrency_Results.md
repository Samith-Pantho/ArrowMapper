# NFR2: API Concurrency Benchmark — Results

**Result: 44/44 endpoints passed (zero failed requests at 30 concurrent users)** — PASS

**Concurrent users per endpoint:** 30
**Requests:** 1320 total | 1320 succeeded | 0 failed | success rate 100.0%

| Category | Endpoint | Method | Req/s | Mean (ms) | Median (ms) | P95 (ms) | Success | Failed | Result |
|----------|----------|--------|-------|-----------|-------------|----------|---------|--------|--------|
| Auth | Login | POST `/auth/login` | 3.6 | 4396.2 | 4297.3 | 8280.9 | 30 | 0 | PASS |
| Auth | Signup | POST `/auth/signup` | 3.51 | 4444.3 | 4382.3 | 8204.2 | 30 | 0 | PASS |
| Auth | List companies (public) | GET `/auth/companies` | 347.74 | 29.2 | 29.7 | 43.4 | 30 | 0 | PASS |
| Auth | Refresh token | POST `/auth/refresh` | 186.26 | 69.4 | 70.0 | 106.7 | 30 | 0 | PASS |
| Auth | Logout | POST `/auth/logout` | 148.26 | 92.1 | 93.7 | 155.8 | 30 | 0 | PASS |
| Documents | Create document | POST `/documents` | 49.97 | 294.7 | 285.7 | 533.1 | 30 | 0 | PASS |
| Documents | List documents | GET `/documents` | 142.87 | 88.3 | 83.0 | 162.0 | 30 | 0 | PASS |
| Documents | Get document | GET `/documents/3e65d190-ce4f-4133-9591-d30bd8fbddd3` | 140.13 | 90.9 | 89.7 | 165.7 | 30 | 0 | PASS |
| Documents | Save document version | PUT `/documents/3e65d190-ce4f-4133-9591-d30bd8fbddd3/versions` | 51.83 | 294.0 | 289.8 | 515.8 | 30 | 0 | PASS |
| Documents | Version history | GET `/documents/3e65d190-ce4f-4133-9591-d30bd8fbddd3/versions` | 131.23 | 101.1 | 100.7 | 172.9 | 30 | 0 | PASS |
| Documents | Latest version | GET `/documents/3e65d190-ce4f-4133-9591-d30bd8fbddd3/versions/latest` | 95.76 | 142.8 | 141.7 | 256.5 | 30 | 0 | PASS |
| Documents | Specific version | GET `/documents/3e65d190-ce4f-4133-9591-d30bd8fbddd3/versions/752337ae-bd92-4d9a-b7ba-ed895c807507` | 79.88 | 168.3 | 164.6 | 303.4 | 30 | 0 | PASS |
| Documents | Export document | GET `/documents/3e65d190-ce4f-4133-9591-d30bd8fbddd3/export` | 103.34 | 132.0 | 131.8 | 234.1 | 30 | 0 | PASS |
| Documents | Delete document | DELETE `/documents/3e65d190-ce4f-4133-9591-d30bd8fbddd3` | 29.97 | 480.2 | 467.8 | 567.4 | 30 | 0 | PASS |
| Ontology | Ontology status | GET `/ontology/status` | 21.34 | 1296.7 | 1329.7 | 1351.2 | 30 | 0 | PASS |
| Ontology | List PCA classes | GET `/ontology/pca-rdl/classes` | 40.51 | 540.7 | 595.7 | 689.2 | 30 | 0 | PASS |
| Ontology | All qualities | GET `/ontology/pca-rdl/all-qualities` | 44.89 | 425.4 | 452.2 | 589.8 | 30 | 0 | PASS |
| Ontology | All activities | GET `/ontology/pca-rdl/all-activities` | 64.73 | 338.2 | 372.5 | 405.9 | 30 | 0 | PASS |
| Ontology | Named graphs | GET `/ontology/named-graphs` | 31.86 | 826.3 | 862.1 | 887.9 | 30 | 0 | PASS |
| Ontology | Custom graph status | GET `/ontology/custom-status?named_graph=http://arrowmapper/custom-mappings/centrifugal-pump` | 23.94 | 1132.5 | 1173.8 | 1197.2 | 30 | 0 | PASS |
| Ontology | Mapped classes | GET `/ontology/mapped-classes` | 55.3 | 387.3 | 423.3 | 476.4 | 30 | 0 | PASS |
| Ontology | Mapped classes + labels | GET `/ontology/mapped-classes-with-labels` | 58.53 | 375.4 | 414.8 | 456.7 | 30 | 0 | PASS |
| Ontology | Class mappings | GET `/ontology/class-mappings?class_uri=http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585` | 35.48 | 739.0 | 771.4 | 790.0 | 30 | 0 | PASS |
| Ontology | Generate ontology TTL | POST `/ontology/generate` | 57.75 | 265.8 | 275.7 | 445.1 | 30 | 0 | PASS |
| Ontology | Ontology files list | GET `/ontology/files` | 126.66 | 97.1 | 97.7 | 172.2 | 30 | 0 | PASS |
| Validation | Validate inline | POST `/validation/752337ae-bd92-4d9a-b7ba-ed895c807507/validate-inline` | 193.7 | 52.8 | 54.3 | 78.3 | 30 | 0 | PASS |
| Validation | Full validation (empty) | POST `/validation/validate` | 189.84 | 55.2 | 55.0 | 82.6 | 30 | 0 | PASS |
| Comparison | My company classes | GET `/comparison/my-classes` | 95.52 | 141.5 | 141.8 | 233.9 | 30 | 0 | PASS |
| Comparison | Class versions | GET `/comparison/class-versions?class_uri=http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585&company_id=67c76733-0f87-4e52-95eb-a466cc58809f` | 107.29 | 113.7 | 114.0 | 188.0 | 30 | 0 | PASS |
| Comparison | Version class data | GET `/comparison/version-class-data?version_id=752337ae-bd92-4d9a-b7ba-ed895c807507&class_uri=http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585` | 112.52 | 108.1 | 106.7 | 179.0 | 30 | 0 | PASS |
| Comparison | Export CSV | POST `/comparison/export` | 108.45 | 145.7 | 150.2 | 202.5 | 30 | 0 | PASS |
| Companies | Create company | POST `/companies` | 64.66 | 227.7 | 231.2 | 384.4 | 30 | 0 | PASS |
| Companies | List companies | GET `/companies` | 173.36 | 67.8 | 69.4 | 115.7 | 30 | 0 | PASS |
| Companies | Get company | GET `/companies/67c76733-0f87-4e52-95eb-a466cc58809f` | 214.4 | 50.1 | 45.4 | 85.3 | 30 | 0 | PASS |
| Companies | Update company | PUT `/companies/67c76733-0f87-4e52-95eb-a466cc58809f` | 42.9 | 318.1 | 327.3 | 345.7 | 30 | 0 | PASS |
| Companies | Delete company | DELETE `/companies/67c76733-0f87-4e52-95eb-a466cc58809f` | 44.29 | 311.0 | 319.3 | 330.3 | 30 | 0 | PASS |
| Users | List users | GET `/users` | 120.42 | 114.4 | 114.0 | 200.2 | 30 | 0 | PASS |
| Users | Update user role | PATCH `/users/placeholder/role` | 82.33 | 172.6 | 167.3 | 303.8 | 30 | 0 | PASS |
| Audit | Audit logs | GET `/audit` | 95.63 | 145.8 | 146.4 | 262.1 | 30 | 0 | PASS |
| Audit | Audit actions | GET `/audit/actions` | 329.05 | 30.0 | 30.9 | 44.8 | 30 | 0 | PASS |
| Audit | Audit types | GET `/audit/types` | 318.85 | 29.6 | 30.7 | 49.3 | 30 | 0 | PASS |
| Audit | Audit users | GET `/audit/users` | 145.82 | 91.0 | 96.6 | 137.5 | 30 | 0 | PASS |
| Infrastructure | Root | GET `/` | 498.44 | 13.9 | 13.6 | 22.0 | 30 | 0 | PASS |
| Infrastructure | Health check | GET `/health` | 497.82 | 14.1 | 12.7 | 29.6 | 30 | 0 | PASS |
