# NFR4: Single-Command Deployment — Results

**Mode:** `soft`
**Deploy command:** `docker compose up -d`

**Result:** 4/4 services healthy — PASS
**Time to all-healthy:** 11.3s

| Service | Container | Port | Docker Health | Probe | Status |
|---------|-----------|------|----------------|-------|--------|
| PostgreSQL 15 | arrow_mapper_postgres | 5432 | healthy | tcp:5432 reachable=True | PASS |
| GraphDB 10.5.0 | arrow_mapper_graphdb | 7200 | healthy | GET http://localhost:7200/rest/repositories -> 200 | PASS |
| FastAPI Backend | arrow_mapper_backend | 8000 | healthy | GET http://localhost:8000/health -> 200 | PASS |
| React Frontend | arrow_mapper_frontend | 5000 | healthy | GET http://localhost:5000 -> 200 | PASS |

**Total containers:** 4 | **Deploy command:** `docker compose up -d`
