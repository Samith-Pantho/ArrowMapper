# NFR2: API Concurrency Benchmark — Results

**Result: 45/45 endpoints passed (zero failed requests at 30 concurrent users)** — PASS

**Concurrent users per endpoint:** 30
**Requests:** 1350 total | 1350 succeeded | 0 failed | success rate 100.0%

| Category | Endpoint | Method | Req/s | Mean (ms) | Median (ms) | P95 (ms) | Success | Failed | Result |
|----------|----------|--------|-------|-----------|-------------|----------|---------|--------|--------|
| Auth | Login | POST `/auth/login` | 5.31 | 2938.7 | 2911.5 | 5421.4 | 30 | 0 | PASS |
| Auth | Signup | POST `/auth/signup` | 5.19 | 2987.8 | 2975.2 | 5551.6 | 30 | 0 | PASS |
| Auth | List companies (public) | GET `/auth/companies` | 146.17 | 88.1 | 84.7 | 174.1 | 30 | 0 | PASS |
| Auth | Refresh token | POST `/auth/refresh` | 264.76 | 47.5 | 47.4 | 74.9 | 30 | 0 | PASS |
| Auth | Logout | POST `/auth/logout` | 227.07 | 60.9 | 60.2 | 103.3 | 30 | 0 | PASS |
| Documents | Create document | POST `/documents` | 75.87 | 200.0 | 203.8 | 354.1 | 30 | 0 | PASS |
| Documents | List documents | GET `/documents` | 43.7 | 356.5 | 357.3 | 630.3 | 30 | 0 | PASS |
| Documents | Get document | GET `/documents/84e65512-3ac3-43bf-ae86-41dcb1601538` | 225.89 | 58.1 | 58.3 | 101.6 | 30 | 0 | PASS |
| Documents | Save document version | PUT `/documents/84e65512-3ac3-43bf-ae86-41dcb1601538/versions` | 74.72 | 202.4 | 196.9 | 358.6 | 30 | 0 | PASS |
| Documents | Version history | GET `/documents/84e65512-3ac3-43bf-ae86-41dcb1601538/versions` | 60.08 | 248.1 | 265.6 | 452.5 | 30 | 0 | PASS |
| Documents | Latest version | GET `/documents/84e65512-3ac3-43bf-ae86-41dcb1601538/versions/latest` | 167.43 | 81.4 | 82.9 | 135.3 | 30 | 0 | PASS |
| Documents | Specific version | GET `/documents/84e65512-3ac3-43bf-ae86-41dcb1601538/versions/b09852e7-028a-41d1-98ed-a700bdb5c39e` | 166.88 | 81.9 | 82.2 | 139.8 | 30 | 0 | PASS |
| Documents | Export document | GET `/documents/84e65512-3ac3-43bf-ae86-41dcb1601538/export` | 236.96 | 52.7 | 51.9 | 84.9 | 30 | 0 | PASS |
| Documents | Delete document | DELETE `/documents/84e65512-3ac3-43bf-ae86-41dcb1601538` | 36.58 | 401.5 | 409.1 | 474.0 | 30 | 0 | PASS |
| Ontology | Ontology status | GET `/ontology/status` | 23.17 | 1213.3 | 1236.1 | 1260.8 | 30 | 0 | PASS |
| Ontology | List PCA classes | GET `/ontology/pca-rdl/classes` | 68.53 | 319.7 | 348.1 | 405.2 | 30 | 0 | PASS |
| Ontology | All qualities | GET `/ontology/pca-rdl/all-qualities` | 77.38 | 267.2 | 291.4 | 337.6 | 30 | 0 | PASS |
| Ontology | All activities | GET `/ontology/pca-rdl/all-activities` | 93.81 | 236.4 | 263.1 | 284.0 | 30 | 0 | PASS |
| Ontology | Named graphs | GET `/ontology/named-graphs` | 31.75 | 887.4 | 900.9 | 925.4 | 30 | 0 | PASS |
| Ontology | Custom graph status | GET `/ontology/custom-status?named_graph=http://arrowmapper/custom-mappings/centrifugal-pump` | 40.27 | 612.4 | 690.1 | 704.1 | 30 | 0 | PASS |
| Ontology | Mapped classes | GET `/ontology/mapped-classes` | 68.83 | 292.2 | 304.1 | 394.3 | 30 | 0 | PASS |
| Ontology | Mapped classes + labels | GET `/ontology/mapped-classes-with-labels` | 74.31 | 260.8 | 272.7 | 360.2 | 30 | 0 | PASS |
| Ontology | Class mappings | GET `/ontology/class-mappings?class_uri=http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585` | 49.04 | 541.3 | 559.4 | 577.2 | 30 | 0 | PASS |
| Ontology | Generate ontology TTL | POST `/ontology/generate` | 95.89 | 167.3 | 176.0 | 268.9 | 30 | 0 | PASS |
| Ontology | Ontology files list | GET `/ontology/files` | 212.42 | 66.4 | 69.3 | 108.4 | 30 | 0 | PASS |
| Validation | Validate inline | POST `/validation/b09852e7-028a-41d1-98ed-a700bdb5c39e/validate-inline` | 352.25 | 33.8 | 33.4 | 46.8 | 30 | 0 | PASS |
| Validation | Full validation (empty) | POST `/validation/validate` | 336.22 | 30.2 | 30.3 | 49.2 | 30 | 0 | PASS |
| Comparison | My company classes | GET `/comparison/my-classes` | 188.74 | 77.0 | 83.7 | 112.6 | 30 | 0 | PASS |
| Comparison | Class versions | GET `/comparison/class-versions?class_uri=http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585&company_id=ad8990ad-3013-4861-af71-16d7816308c1` | 275.08 | 44.1 | 43.2 | 74.8 | 30 | 0 | PASS |
| Comparison | Version class data | GET `/comparison/version-class-data?version_id=b09852e7-028a-41d1-98ed-a700bdb5c39e&class_uri=http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003585` | 217.73 | 59.3 | 57.0 | 99.7 | 30 | 0 | PASS |
| Comparison | Export CSV | POST `/comparison/export` | 285.1 | 52.2 | 55.8 | 67.0 | 30 | 0 | PASS |
| Companies | Create company | POST `/companies/` | 113.99 | 125.5 | 125.9 | 222.7 | 30 | 0 | PASS |
| Companies | List companies | GET `/companies/` | 195.72 | 72.6 | 72.3 | 121.4 | 30 | 0 | PASS |
| Companies | Get company | GET `/companies/ad8990ad-3013-4861-af71-16d7816308c1` | 350.39 | 34.8 | 34.4 | 52.4 | 30 | 0 | PASS |
| Companies | Update company | PUT `/companies/ad8990ad-3013-4861-af71-16d7816308c1` | 123.55 | 115.8 | 120.3 | 203.9 | 30 | 0 | PASS |
| Companies | Delete company | DELETE `/companies/ad8990ad-3013-4861-af71-16d7816308c1` | 66.83 | 200.1 | 206.4 | 213.2 | 30 | 0 | PASS |
| Users | List users | GET `/users/` | 115.92 | 121.3 | 127.7 | 194.0 | 30 | 0 | PASS |
| Users | Update user role | PATCH `/users/41994d23-52d4-4cbb-8166-2918e6454f47/role` | 104.33 | 132.6 | 132.2 | 230.5 | 30 | 0 | PASS |
| Audit | Audit logs | GET `/audit/` | 125.58 | 113.1 | 115.3 | 196.5 | 30 | 0 | PASS |
| Audit | Audit actions | GET `/audit/actions` | 423.25 | 26.7 | 27.2 | 36.5 | 30 | 0 | PASS |
| Audit | Audit types | GET `/audit/types` | 448.97 | 24.0 | 24.8 | 36.4 | 30 | 0 | PASS |
| Audit | Audit users | GET `/audit/users` | 94.46 | 145.9 | 158.9 | 264.6 | 30 | 0 | PASS |
| Infrastructure | Root | GET `/` | 731.72 | 10.2 | 10.5 | 17.5 | 30 | 0 | PASS |
| Infrastructure | Health check | GET `/health` | 751.84 | 10.4 | 9.8 | 17.0 | 30 | 0 | PASS |
| Ontology | Download ontology file | GET `/ontology/download/019ee6ed-2683-4b2c-a84b-ce369ab6a5f5` | 137.93 | 160.4 | 180.1 | 189.9 | 30 | 0 | PASS |
