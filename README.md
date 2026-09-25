# ArrowMapper

ArrowMapper is a full-stack application for ontology-driven document template management with company-scoped property mapping and immutable versioning.

## Overview

The repository contains:
- `backend/`: FastAPI backend with PostgreSQL, Redis, and GraphDB integration
- `frontend-react/`: React frontend using Zustand for state management
- `docker-compose.yml`: local development stack for backend, frontend, PostgreSQL, GraphDB, and Redis
- `.env.example`: environment configuration template

## Quick Start

### Docker

From the repository root:

```bash
cp .env.example .env
docker-compose up -d
docker-compose ps
```

Then visit:
- React frontend: `http://localhost:5000`
- FastAPI backend: `http://localhost:8000`
- Swagger UI: `http://localhost:8000/docs`

### GraphDB provisioning (automatic)

`docker compose up -d` starts all four services. On backend startup, `provision_graphdb()`
(`backend/app/infrastructure/graphdb_bootstrap.py`) checks whether the `pca_rdl` repository
already exists and already has data; if GraphDB is empty it creates the repository with the
**OWL2-RL** ruleset and uploads the four core ontology files from `IDO-PCA RDL/` into the
named graph `http://rds.posccaesar.org/ontology/plm/ont/core`:

- `PLM Core.ttl`
- `PLM Equipment.ttl`
- `PLM Process.ttl`
- `PLM Uom.ttl`

This is idempotent — it's a no-op once already provisioned, so it runs safely on every
`docker compose up`. Watch `docker compose logs backend` on first boot to see it happen.
Verify the load once the backend is healthy: `GET http://localhost:8000/api/v1/ontology/pca-rdl/classes`
should return a non-empty list, and `GET http://localhost:8000/api/v1/ontology/status`
(admin token required) should report `"status": "ready"`.

Company-specific ontologies are loaded afterwards through ArrowMapper's own Ontology
Management page, which writes them into their own named graphs and leaves the PCA RDL
core untouched.

> **Note.** `docker compose down -v` removes the `graphdb_data` volume along with the
> repository and its loaded modules — auto-provisioning simply runs again on the next
> `docker compose up`. `docker compose down` without `-v` preserves it.

#### Manual fallback

If auto-provisioning fails (check the backend logs for `GraphDB auto-provisioning failed:
...`) — e.g. GraphDB took longer than expected to come up, or the `IDO-PCA RDL/` bind mount
isn't available — it can still be done by hand:

1. Open the GraphDB Workbench at `http://localhost:7200` and go to
   **Setup -> Repositories -> Create -> GraphDB Repository**.
2. Set **Repository ID** to `pca_rdl` (must match `PCA_RDL_REPOSITORY` in `.env`) and
   **Ruleset** to `OWL2-RL`. Leave the remaining settings at their defaults.
3. Go to **Import -> RDF -> Upload RDF files** and upload the four files listed above,
   all into the single named graph `http://rds.posccaesar.org/ontology/plm/ont/core`
   (not one graph per file — the backend's queries cross module boundaries).
4. Restart the backend (`docker compose restart backend`) so it picks up the newly
   loaded ontology.

### Local Development

#### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

#### Frontend

```bash
cd frontend-react
npm install
npm start
```

## Services

| Service | URL | Description |
|---|---|---|
| React frontend | `http://localhost:5000` | Web UI |
| FastAPI backend | `http://localhost:8000` | REST API |
| Swagger UI | `http://localhost:8000/docs` | API documentation |
| PostgreSQL | `localhost:5432` | Database |
| GraphDB | `localhost:7200` | Ontology store |
| Redis | `localhost:6379` | Cache |

## Repository Structure

```
ArrowMapper/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/routes/
│   │   │   ├── auth.py
│   │   │   ├── documents.py
│   │   │   ├── ontology.py
│   │   │   └── mappings.py
│   │   ├── infrastructure/
│   │   │   ├── database.py
│   │   │   ├── graphdb.py
│   │   │   ├── logging.py
│   │   │   └── settings.py
│   │   ├── models/
│   │   │   ├── base.py
│   │   │   └── models.py
│   │   ├── schemas/
│   │   │   └── schemas.py
│   │   ├── services/
│   │   │   ├── auth_service.py
│   │   │   ├── document_service.py
│   │   │   ├── ontology_service.py
│   │   │   ├── mapping_service.py
│   │   │   └── validation_service.py
│   │   └── shared/
│   │       └── auth_utils.py
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── README.md
│   └── pytest.ini
├── frontend-react/
│   ├── public/
│   ├── src/
│   ├── package.json
│   ├── tailwind.config.js
│   └── README.md
├── docker-compose.yml
├── .env.example
└── README.md
```

## Backend

The backend provides APIs for:
- Authentication with JWT access and refresh tokens
- Document management with immutable version history
- Ontology querying from GraphDB
- Company-specific property mapping
- Inline validation and correction suggestions
- Audit logging and compliance tracking

### Backend Technologies

- FastAPI 0.104.1
- PostgreSQL 15
- SQLAlchemy 2.0.23
- GraphDB 10.5.0
- Redis 7
- python-jose, bcrypt, Pydantic

### Backend Files of Note

- `backend/app/main.py`
- `backend/app/api/routes/auth.py`
- `backend/app/api/routes/documents.py`
- `backend/app/api/routes/ontology.py`
- `backend/app/api/routes/mappings.py`
- `backend/app/infrastructure/database.py`
- `backend/app/infrastructure/graphdb.py`
- `backend/app/infrastructure/settings.py`
- `backend/app/models/models.py`
- `backend/app/schemas/schemas.py`
- `backend/app/services/document_service.py`
- `backend/app/services/mapping_service.py`
- `backend/app/shared/auth_utils.py`

## React Frontend

The frontend is a React single-page application with:
- Login and JWT session management
- Document creation and version workflow
- 4-level ontology selection cascade
- Quality and potential property mapping interface
- Validation feedback during mapping

### Frontend Technologies

- React 18.2.0
- React Router 6.20.0
- Zustand 4.4.0
- Axios 1.6.0
- Tailwind CSS 3.3.0
- Create React App

### Frontend Files of Note

- `frontend-react/src/api/client.js`
- `frontend-react/src/store/index.js`
- `frontend-react/src/components/shared.jsx`
- `frontend-react/src/pages/Login.jsx`
- `frontend-react/src/pages/Dashboard.jsx`
- `frontend-react/src/pages/Documents.jsx`
- `frontend-react/src/pages/Editor.jsx`
- `frontend-react/src/pages/Mappings.jsx`

## API Summary

### Authentication
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh`

### Documents
- `GET /api/v1/documents`
- `POST /api/v1/documents`
- `GET /api/v1/documents/{id}`
- `PUT /api/v1/documents/{id}/versions`
- `GET /api/v1/documents/{id}/versions`
- `DELETE /api/v1/documents/{id}`

### Ontology
- `GET /api/v1/ontology/ido/superclasses`
- `GET /api/v1/ontology/ido/subclasses`
- `GET /api/v1/ontology/pca-rdl/classes`
- `GET /api/v1/ontology/pca-rdl/properties`
- `POST /api/v1/ontology/verify-uris`

### Validation
- `POST /api/v1/validation/validate`
- `POST /api/v1/validation/{id}/validate-inline`

### Infrastructure
- `GET /health`

## Docker Commands

```bash
docker-compose logs -f
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose ps
docker-compose down
docker-compose down -v
docker-compose build --no-cache
docker-compose up -d
docker-compose exec backend sh
docker-compose exec frontend sh
docker-compose restart backend
docker-compose restart frontend
```

## Configuration

Edit `.env` after copying from `.env.example`.

Key values include:
- `POSTGRES_PASSWORD`
- `GRAPHDB_USERNAME` / `GRAPHDB_PASSWORD`
- `SECRET_KEY`
- `FRONTEND_PORT`
- `BACKEND_PORT`

## Production Checklist

- Change `SECRET_KEY` to a strong random string
- Update database credentials
- Configure `CORS_ORIGINS` for production domains
- Set `ENVIRONMENT=production`
- Enable HTTPS for frontend and backend
- Use production-grade PostgreSQL and GraphDB instances
- Remove development volume mounts if not needed
- Add database backup and monitoring

## Troubleshooting

### Services do not start

```bash
docker ps
docker-compose logs backend
docker-compose logs frontend
docker-compose build --no-cache
```

### Port conflict

Update `.env` values or use alternate ports:
- `FRONTEND_PORT`
- `BACKEND_PORT`

### Database initialization issues

```bash
docker-compose down -v
docker-compose build --no-cache
docker-compose up -d
```

### Frontend cannot reach backend

Confirm backend API URL in browser DevTools, and verify that the frontend is calling `http://localhost:8000/api/v1`.

## Additional Documentation

- Backend details: `backend/README.md`
- Frontend details: `frontend-react/README.md`
