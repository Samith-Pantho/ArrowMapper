# NFR4: Single-Command Deployment — Results

Both modes below were run in this order within a single invocation: **hard** (full teardown + rebuild-from-scratch) first, then **soft** (restart on top of the images the hard run just built).

## Hard mode

**Started at:** 2026-09-25T09:09:33 | **Finished at:** 2026-09-25T09:25:06
**Deploy command:** `docker compose up -d`

**Result:** 4/4 services healthy — PASS
**Teardown/rebuild duration:** 873.8s
**Time to all-healthy:** 9.9s
**Total mode duration:** 932.7s

| Service | Container | Port | Docker Health | Probe | Status |
|---------|-----------|------|----------------|-------|--------|
| PostgreSQL 15 | arrow_mapper_postgres | 5432 | healthy | tcp:5432 reachable=True | PASS |
| GraphDB 10.5.0 | arrow_mapper_graphdb | 7200 | healthy | GET http://localhost:7200/rest/repositories -> 200 | PASS |
| FastAPI Backend | arrow_mapper_backend | 8000 | healthy | GET http://localhost:8000/health -> 200 | PASS |
| React Frontend | arrow_mapper_frontend | 5000 | healthy | GET http://localhost:5000 -> 200 | PASS |

**PCA RDL ontology auto-provisioning** (backend/app/infrastructure/graphdb_bootstrap.py):

- Backend healthy at (host clock): 2026-09-25T09:24:55
- Outcome: Loaded fresh (expected in hard mode — volume was wiped)
- Outcome logged at (backend container's own clock — informational only, not used for the duration below since it may not share the host's clock/timezone): 2026-09-25T06:24:51.248084
- Time from backend-healthy to outcome (host clock, both ends): 0.1s
- Log line: `PCA RDL ontology loaded: 234 classes, 144 qualities, 42 activities.`

## Soft mode

**Started at:** 2026-09-25T09:25:06 | **Finished at:** 2026-09-25T09:25:58
**Deploy command:** `docker compose up -d`

**Result:** 4/4 services healthy — PASS
**Teardown/rebuild duration:** 11.4s
**Time to all-healthy:** 10.8s
**Total mode duration:** 52.5s

| Service | Container | Port | Docker Health | Probe | Status |
|---------|-----------|------|----------------|-------|--------|
| PostgreSQL 15 | arrow_mapper_postgres | 5432 | healthy | tcp:5432 reachable=True | PASS |
| GraphDB 10.5.0 | arrow_mapper_graphdb | 7200 | healthy | GET http://localhost:7200/rest/repositories -> 200 | PASS |
| FastAPI Backend | arrow_mapper_backend | 8000 | healthy | GET http://localhost:8000/health -> 200 | PASS |
| React Frontend | arrow_mapper_frontend | 5000 | healthy | GET http://localhost:5000 -> 200 | PASS |

**PCA RDL ontology auto-provisioning** (backend/app/infrastructure/graphdb_bootstrap.py):

- Backend healthy at (host clock): 2026-09-25T09:25:47
- Outcome: Already loaded, skipped (expected in soft mode — volume kept)
- Outcome logged at (backend container's own clock — informational only, not used for the duration below since it may not share the host's clock/timezone): 2026-09-25T06:25:37.962063
- Time from backend-healthy to outcome (host clock, both ends): 0.2s
- Log line: `PCA RDL ontology already loaded (234 classes) — skipping upload.`
