# NFR4: Single-Command Deployment — Results

Both modes below were run in this order within a single invocation: **hard** (full teardown + rebuild-from-scratch) first, then **soft** (restart on top of the images the hard run just built).

## Hard mode

**Started at:** 2026-08-28T14:01:11 | **Finished at:** 2026-08-28T14:04:34
**Deploy command:** `docker compose up -d`

**Result:** 4/4 services healthy — PASS
**Teardown/rebuild duration:** 164.7s
**Time to all-healthy:** 14.7s
**Total mode duration:** 203.0s

| Service | Container | Port | Docker Health | Probe | Status |
|---------|-----------|------|----------------|-------|--------|
| PostgreSQL 15 | arrow_mapper_postgres | 5432 | healthy | tcp:5432 reachable=True | PASS |
| GraphDB 10.5.0 | arrow_mapper_graphdb | 7200 | healthy | GET http://localhost:7200/rest/repositories -> 200 | PASS |
| FastAPI Backend | arrow_mapper_backend | 8000 | healthy | GET http://localhost:8000/health -> 200 | PASS |
| React Frontend | arrow_mapper_frontend | 5000 | healthy | GET http://localhost:5000 -> 200 | PASS |

## Soft mode

**Started at:** 2026-08-28T14:04:34 | **Finished at:** 2026-08-28T14:05:23
**Deploy command:** `docker compose up -d`

**Result:** 4/4 services healthy — PASS
**Teardown/rebuild duration:** 12.3s
**Time to all-healthy:** 14.2s
**Total mode duration:** 49.3s

| Service | Container | Port | Docker Health | Probe | Status |
|---------|-----------|------|----------------|-------|--------|
| PostgreSQL 15 | arrow_mapper_postgres | 5432 | healthy | tcp:5432 reachable=True | PASS |
| GraphDB 10.5.0 | arrow_mapper_graphdb | 7200 | healthy | GET http://localhost:7200/rest/repositories -> 200 | PASS |
| FastAPI Backend | arrow_mapper_backend | 8000 | healthy | GET http://localhost:8000/health -> 200 | PASS |
| React Frontend | arrow_mapper_frontend | 5000 | healthy | GET http://localhost:5000 -> 200 | PASS |
