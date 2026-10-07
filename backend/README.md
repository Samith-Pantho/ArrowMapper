# ArrowMapper Backend

Ontology-driven document template management and company property mapping system. Built with FastAPI, PostgreSQL, and GraphDB.

## Overview

ArrowMapper backend provides REST APIs for:
- **Authentication**: JWT-based user authentication with signup, login, token refresh, and rate limiting
- **Document Management**: Create, version, and manage ontology-driven templates with full version
  history, plus JSON export of a document version's content
- **Ontology Integration**: Load and query PCA RDL ontologies via GraphDB SPARQL
- **Ontology Builder**: Generate custom Turtle ontology files from mapped PCA RDL classes
- **Property Mapping**: Map company-specific properties to PCA RDL quality and potential (activity) properties
- **Multi-Layer Validation**: 4-layer pipeline — Completeness, IRI Syntax, Term Existence, and Class–Property Applicability checks
- **Company Management**: Admin-managed company registry with user assignment
- **Cross-Company Comparison**: Compare ontology mappings across companies, with a CSV export
  scoped to the exact companies/document versions/classes selected
- **Audit Logging**: Comprehensive append-only audit trail for all user actions

## Technical Stack

- **Framework**: FastAPI 0.104.1
- **Database**: PostgreSQL with SQLAlchemy 2.0.23 ORM, Alembic 1.13.0 migrations
- **Ontology Store**: GraphDB (SPARQL queries via HTTP)
- **Authentication**: JWT (python-jose) + bcrypt / passlib
- **Validation**: Pydantic 2.5+, rdflib 6.3.2 — the four validation layers are a custom hand-rolled
  pipeline in `validation_service.py`, not the `pySHACL`/`owlready2` libraries
- **File Upload**: python-multipart 0.0.6
- **HTTP Client**: httpx 0.25.2
- **Containerization**: Docker + Docker Compose

## Project Structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                          # FastAPI app entry point, startup seed
│   ├── api/
│   │   ├── deps.py                      # Shared dependencies (get_db, get_current_user, get_admin_user,
│   │   │                                 #   get_system_admin_user, require_document_access —
│   │   │                                 #   company-ownership checks)
│   │   └── routes/
│   │       ├── auth.py                  # Login, signup, refresh, logout
│   │       ├── documents.py             # Document CRUD, versioning, export JSON
│   │       ├── ontology.py              # PCA RDL queries, ontology load/generate/download
│   │       ├── validation.py            # 4-layer pipeline + inline row validation for mapping rows
│   │       ├── comparison.py            # Cross-company mapping comparison and CSV export
│   │       ├── company.py               # Company management (admin, except get-by-id)
│   │       ├── users.py                 # User listing + role management (System company admins only)
│   │       └── audit.py                 # Audit log queries
│   ├── infrastructure/
│   │   ├── settings.py                  # Pydantic-settings configuration
│   │   ├── database.py                  # SQLAlchemy engine and session
│   │   ├── logging.py                   # Logging configuration
│   │   └── graphdb.py                   # GraphDB SPARQL HTTP client
│   ├── models/
│   │   ├── base.py                      # BaseModel with shared metadata
│   │   └── models.py                    # 12 SQLAlchemy ORM models
│   ├── schemas/
│   │   └── schemas.py                   # Pydantic request/response schemas
│   ├── services/
│   │   ├── auth_service.py              # User auth, token management, rate limiting
│   │   ├── document_service.py          # Document CRUD and versioning
│   │   ├── ontology_service.py          # PCA RDL SPARQL facade, ontology file generation
│   │   ├── validation_service.py        # Inline row validation + 4-layer document pipeline
│   │   ├── comparison_service.py        # Cross-company mapping comparison + CSV export
│   │   ├── company_service.py           # Company CRUD
│   │   ├── user_service.py              # User listing + role management
│   │   └── audit_service.py             # Audit log writes
│   ├── shared/
│   │   └── auth_utils.py                # JWT generation/decoding, password hashing
│   └── tests/                           # Test suite
├── data/                                # Static data files
├── requirements.txt                     # Python dependencies
├── Dockerfile                           # Multi-stage Docker build
├── dev.sh                               # Development startup script
└── README.md                            # This file
```

## Database Schema

### Tables

#### 1. company
```
company_id      VARCHAR(36) PRIMARY KEY | UUID
company_name    VARCHAR(255) NOT NULL    | Unique company name (indexed)
contact_email   VARCHAR(255)            | Contact email
contact_phone   VARCHAR(20)             | Contact phone
status          VARCHAR(50)             | active | inactive | deleted
```

#### 2. user
```
user_id         VARCHAR(36) PRIMARY KEY | UUID
company_id      FK → company            | Required
email           VARCHAR(255) UNIQUE     | Indexed
full_name       VARCHAR(255)            |
password_hash   VARCHAR(255) NOT NULL   | bcrypt
role            VARCHAR(50)             | admin | user
status          VARCHAR(50)             | active | inactive
last_login      DATETIME               | Last successful login
```

#### 3. audit_log (Append-only)
```
audit_log_id    VARCHAR(36) PRIMARY KEY | UUID
user_id         FK → user (nullable)    | "Anonymous" for unauthenticated
action_type     VARCHAR(50) INDEXED     | USER_LOGIN, USER_CREATE, DOCUMENT_SAVE, etc.
entity_type     VARCHAR(50)             | session, document, mapping, company, ontology
entity_id       VARCHAR(36) INDEXED     | ID of affected entity
ip_address      VARCHAR(45)             | IPv4 or IPv6
details         TEXT                    | JSON details
log_type        VARCHAR(10)             | success | error | info (indexed)
create_dt       DATETIME INDEXED        | Event timestamp
```

#### 4. system_config (Key-value store)
```
config_key      VARCHAR(100) PRIMARY KEY | one row per PCA RDL module, e.g. "core"
config_value    TEXT                     | Cached value
updated_at      DATETIME                 | Auto-updated on write
```

#### 5. ontology_file (Generated TTL files)
```
file_id         VARCHAR(36) PRIMARY KEY | UUID
file_name       VARCHAR(255)            | Filename for download
file_path       VARCHAR(1024)           | Absolute path on server
created_by      FK → user               | Admin who generated it
created_by_name VARCHAR(255)            | Denormalised name
created_at      DATETIME                |
```

#### 6. document
```
document_id             VARCHAR(36) PRIMARY KEY | UUID
company_id              FK → company            | Indexed
document_name           VARCHAR(255) NOT NULL    | UNIQUE per company
document_version_latest VARCHAR(10)             | e.g., "1.0", "1.1"
status                  VARCHAR(50)             | active | archived
create_dt               DATETIME                |
create_by               FK → user               |
update_dt               DATETIME                |
update_by               FK → user               |

Constraints: UNIQUE(company_id, document_name)
Indexes: (company_id, status)
```

#### 7. document_history (Immutable version chain)
```
document_history_id  VARCHAR(36) PRIMARY KEY | UUID
document_id          FK → document           | Indexed
company_id           FK → company            |
document_version     VARCHAR(10)             | e.g., "1.0"
previous_history_id  FK → document_history   | NULL for first version
ontology_version     VARCHAR(500)            | PCA RDL version at save time (comma-separated per module)
create_by            FK → user               |
create_dt            DATETIME INDEXED        |

Constraints: UNIQUE(document_id, document_version)
```

#### 8. pca_rdl_ontology (PCA class registry per document version)
```
pca_rdl_id              VARCHAR(36) PRIMARY KEY | UUID
document_history_id     FK → document_history   | Indexed
pca_rdl_class           VARCHAR(255) NOT NULL   | Class label
pca_rdl_class_uri       VARCHAR(500) INDEXED    | PCA RDL class URI
pca_rdl_ontology_version VARCHAR(500)           | Snapshot version (comma-separated per module)
create_by               FK → user               |
create_dt               DATETIME                |

Constraints: UNIQUE(pca_rdl_class_uri, document_history_id)
```

#### 9. pca_rdl_quality (Quality property definitions)
```
pca_rdl_quality_id      VARCHAR(36) PRIMARY KEY | UUID
pca_rdl_id              FK → pca_rdl_ontology   |
pca_rdl_quality_name    VARCHAR(255) NOT NULL    |
pca_rdl_quality_uri     VARCHAR(500)            | Indexed
pca_rdl_quality_unit_type VARCHAR(50)           |
create_by               FK → user               |
create_dt               DATETIME                |

Constraints: UNIQUE(pca_rdl_id, pca_rdl_quality_uri)
```

#### 10. pca_rdl_potential (Activity/potential property definitions)
```
pca_rdl_potential_id        VARCHAR(36) PRIMARY KEY | UUID
pca_rdl_id                  FK → pca_rdl_ontology   |
pca_rdl_potential_name      VARCHAR(255) NOT NULL    |
pca_rdl_potential_uri       VARCHAR(500)            | Indexed
pca_rdl_potential_return_type VARCHAR(100)          |
create_by                   FK → user               |
create_dt                   DATETIME                |

Constraints: UNIQUE(pca_rdl_id, pca_rdl_potential_uri)
```

#### 11. company_mapping_quality
```
company_mapping_quality_id      VARCHAR(36) PRIMARY KEY |
pca_rdl_quality_id              FK → pca_rdl_quality    |
company_id                      FK → company            |
company_mapping_quality_name    VARCHAR(255)            | Company internal name
company_mapping_quality_uri     VARCHAR(500)            | Company internal URI
company_mapping_quality_data_type VARCHAR(100)          |
company_mapping_quality_unit_type VARCHAR(50)           |
confidence_score                FLOAT DEFAULT 1.0       |
create_by                       FK → user               |
create_dt                       DATETIME                |

Indexes: (company_id, pca_rdl_quality_id)
```

#### 12. company_mapping_potential
```
company_mapping_potential_id        VARCHAR(36) PRIMARY KEY |
pca_rdl_potential_id                FK → pca_rdl_potential  |
company_id                          FK → company            |
company_mapping_potential_name      VARCHAR(255)            |
company_mapping_potential_uri       VARCHAR(500)            |
company_mapping_potential_return_type VARCHAR(100)          |
confidence_score                    FLOAT DEFAULT 1.0       |
create_by                           FK → user               |
create_dt                           DATETIME                |

Indexes: (company_id, pca_rdl_potential_id)
```

### Key Relationships

```
company (1) ──→ (N) user
            ├──→ (N) document
            ├──→ (N) company_mapping_quality
            └──→ (N) company_mapping_potential

document (1) ──→ (N) document_history
document_history (1) ──→ (N) pca_rdl_ontology
pca_rdl_ontology (1) ──→ (N) pca_rdl_quality
                    └──→ (N) pca_rdl_potential
pca_rdl_quality (1) ──→ (N) company_mapping_quality
pca_rdl_potential (1) ──→ (N) company_mapping_potential
```

## API Endpoints

### Authentication (`/api/v1/auth`)
```
POST   /login              # Login — returns access + refresh tokens
POST   /signup             # Self-register — auto-login after signup
POST   /refresh            # Refresh access token (body: {current_token})
POST   /logout             # Logout (requires Bearer token)
GET    /companies          # Public list of active companies (for signup dropdown)
```

### Documents (`/api/v1/documents`)
```
POST   /                            # Create document (auto-stamps ontology version)
GET    /                            # List documents (pagination, search, status, date filters)
GET    /{document_id}               # Get document metadata
PUT    /{document_id}/versions      # Server-side revalidate, then save pass/warning or reject error/incomplete
GET    /{document_id}/versions      # List all versions
GET    /{document_id}/versions/latest     # Get latest version with content
GET    /{document_id}/versions/{version_id} # Get specific version
GET    /{document_id}/export        # Export document as JSON (optional version_id)
DELETE /{document_id}               # Soft-delete (status → archived)
```

### Ontology (`/api/v1/ontology`)
```
GET    /status                      # PCA RDL ontology load status in GraphDB
POST   /load                        # Admin: upload PCA RDL .ttl file to GraphDB
GET    /pca-rdl/classes             # All PCA RDL equipment classes
GET    /pca-rdl/all-qualities       # All quality subclasses (PhysicalQuantity)
GET    /pca-rdl/all-activities      # All activity subclasses (Activity)
GET    /named-graphs                # All named graphs (core + custom)
GET    /custom-status               # Class/quality/activity counts for a named graph
GET    /mapped-classes              # PCA class URIs with custom mappings in GraphDB
GET    /mapped-classes-with-labels  # Same, with rdfs:labels
GET    /class-mappings              # Qualities and activities mapped for a class
POST   /generate                    # Admin: generate Turtle file from mapped classes
GET    /download/{file_id}          # Admin: download generated .ttl file
GET    /files                       # Admin: list generated ontology files
```

### Validation (`/api/v1/validation`)
```
POST   /validate                              # 4-layer validation pipeline (completeness + iri_syntax + term_existence + applicability)
POST   /{document_version_id}/validate-inline # Inline row-level validation (name, URI, completeness)
```
The four layers (Completeness, IRI Syntax, Term Existence, Class–Property Applicability) are
invoked internally by the `/validate` pipeline endpoint — they are not exposed as separate routes.
`/{document_version_id}/validate-inline` is a lighter-weight, per-row check used by the document
editor on field blur (required name, URI format, and completeness of the remaining fields).

The version-save endpoint invokes the same pipeline independently of any earlier frontend
validation. `pass` and `warning` create a version and persist the validation status and summary;
`error` returns HTTP 422, while an unavailable/incomplete ontology check returns HTTP 503. Both
rejection outcomes create an audit entry and no version-scoped rows.

### Comparison (`/api/v1/comparison`)
```
GET    /my-classes                  # PCA RDL classes mapped by the caller's company, with versions
GET    /class-versions              # Document versions from another company for a given class
GET    /version-class-data          # Quality/activity mapping data for one (version, class) pair
POST   /export                      # Export a comparison CSV for the given selections
```
`POST /export` takes `{"items": [{"company_id", "document_id", "version_id", "class_uri"}, ...]}` —
each item pins one company's specific document version for one class, so the exported CSV matches
exactly the (company, version, class) combinations the caller selected, not a company's entire
mapping set. The CSV groups rows by class and matches properties by PCA URI across companies,
mirroring the Cross-Company Comparison screen's per-class tables.

### Companies (`/api/v1/companies`) — Admin only except GET by ID
```
GET    (collection root, no slash)  # Admin: list all active companies
POST   (collection root, no slash)  # Admin: create company
GET    /{company_id}                # Get company details (self or admin)
PUT    /{company_id}                # Admin: update company
DELETE /{company_id}                # Admin: soft-delete company
```

### Users (`/api/v1/users`) — System company admins only
```
GET    (collection root, no slash)  # List users (search, company filter, pagination)
PATCH  /{user_id}/role              # Change a user's role (admin ↔ user)
```

### Audit (`/api/v1/audit`)
```
GET    (collection root, no slash)  # Query audit logs (filters: entity_id, action_type, log_type, user_id, date range)
GET    /actions                     # List canonical audit action types
GET    /types                       # List canonical audit log types
GET    /users                       # Admin: list users appearing in audit logs
```

### System
```
GET    /         # API info
GET    /health   # Health check
GET    /docs     # Swagger UI
GET    /redoc    # ReDoc
```

## Getting Started

### Prerequisites
- Docker & Docker Compose (recommended)
- OR: Python 3.11+, PostgreSQL, GraphDB

### Quick Start with Docker

1. **Clone and setup**
```bash
cd backend
cp .env.example .env
```

2. **Start services**
```bash
docker-compose up -d
```

3. **Access API**
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Health: http://localhost:8000/health

On first startup, a default admin user is automatically seeded:
- Email: `admin@admin.com`
- Password: `admin`

### GraphDB Initialization (automated)

`docker-compose up` starts an empty GraphDB instance. On backend startup,
`provision_graphdb()` (`app/infrastructure/graphdb_bootstrap.py`, called from the FastAPI
`lifespan` in `app/main.py` alongside `seed_admin_user()`) checks whether the repository
already exists and already has data; if not, it provisions it automatically:

1. **Creates the repository** — `pca_rdl` (or whatever `PCA_RDL_REPOSITORY` is set to),
   ruleset **OWL2-RL** (needed so unit relations declared as PCA subproperties are derived as
   `rdfs:seeAlso`; the mapped quality and activity lists are read from asserted restrictions and
   do not depend on it), from the
   Turtle SAIL config template at `app/infrastructure/resources/pca_rdl_repository_config.ttl`.
2. **Loads the core ontology** — uploads `PLM Core.ttl`, `PLM Equipment.ttl`,
   `PLM Process.ttl`, and `PLM Uom.ttl` (bind-mounted read-only from the repo-root
   `IDO-PCA RDL/` folder into the backend container at `ONTOLOGY_SEED_DIR`, default
   `/app/ontology-seed`) into the **core named graph**:
   ```
   http://rds.posccaesar.org/ontology/plm/ont/core
   ```

This is idempotent (skips repository creation if it exists, skips the upload entirely once
`get_pca_rdl_ontology_status()` reports classes loaded) and never blocks backend startup — a
failure is logged (`GraphDB auto-provisioning failed: ...`) and the app continues in the same
degraded `"unavailable"`/`"empty"` state the rest of the codebase already tolerates.

**Custom named graphs** — there is no fixed custom graph URL; it's a free-text value chosen by
the admin each time a company-specific/custom ontology is uploaded via the app's Admin → Load
Ontology page (`POST /api/v1/ontology/load`). Recommended convention (used by the
`Evaluation/` test scripts):
```
http://arrowmapper/custom-mappings/<descriptive-name>
```
e.g. `http://arrowmapper/custom-mappings/centrifugal-pump`.

Verify the repository is ready:
```bash
curl http://localhost:7200/rest/repositories        # should list "pca_rdl"
curl http://localhost:8000/api/v1/ontology/status \
  -H "Authorization: Bearer <token>"                 # "status" should be "ready"
```

#### Manual fallback / local non-Docker dev

Running the backend outside Docker (see "Local Development Setup" below), or diagnosing a
failed auto-provision, still works the same way it always did:

1. Point `ONTOLOGY_SEED_DIR` at the repo's `IDO-PCA RDL/` folder directly (there's no bind
   mount outside Docker), then restart the backend to re-trigger `provision_graphdb()`.
2. Or provision by hand via the GraphDB Workbench (http://localhost:7200): create repository
   `pca_rdl` with ruleset `OWL2-RL`, then upload the four files above into the core named
   graph — either directly in the Workbench, or via `POST /api/v1/ontology/load`.

### Local Development Setup

1. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Configure environment**
```bash
cp .env.example .env
# Edit .env with your PostgreSQL and GraphDB connection details
```

4. **Run application**
```bash
uvicorn app.main:app --reload
# Or use the dev script:
bash dev.sh
```

## Configuration

### Environment Variables

**Server**
- `SERVER_HOST` - Bind address (default: `0.0.0.0`)
- `SERVER_PORT` - Port (default: `8000`)
- `ENVIRONMENT` - `development` or `production`

**Database**
- `DATABASE_URL` - PostgreSQL connection string (default: `postgresql://arrow_mapper_user:arrow_mapper_pass@postgres:5432/arrow_mapper_db`)
- `DATABASE_POOL_SIZE` - Pool size (default: `20`)
- `DATABASE_MAX_OVERFLOW` - Max overflow connections (default: `30`)
- `DATABASE_POOL_TIMEOUT` - Seconds to wait for a connection before erroring (default: `30`)

**GraphDB**
- `GRAPHDB_URL` - GraphDB server URL (default: `http://graphdb:7200`)
- `PCA_RDL_REPOSITORY` - PCA RDL repository name (default: `pca_rdl`)
- `GRAPHDB_TIMEOUT` - Query timeout in seconds (default: `30`)
- `GRAPHDB_LOAD_TIMEOUT` - Timeout in seconds for ontology uploads and class-mapping deletes, which run the repository's reasoner over what they change (default: `300`)
- `GRAPHDB_USERNAME` / `GRAPHDB_PASSWORD` - HTTP Basic credentials sent on every GraphDB request when both are set (default: unset — GraphDB with security disabled)

**Security**
- `SECRET_KEY` - JWT signing key (change in production!)
- `ACCESS_TOKEN_EXPIRE_MINUTES` - Access token lifetime (default: `480`, i.e., 8 hours)
- `REFRESH_TOKEN_EXPIRE_DAYS` - Refresh token lifetime (default: `7`)
- `JWT_ALGORITHM` - JWT signing algorithm (default: `HS256`; `ALGORITHM` also accepted)
- `BCRYPT_ROUNDS` - bcrypt cost factor (default: `12`)
- `CORS_ORIGINS` - comma-separated allowed origins for CORS, or `*` for any origin (default: `*`)

**File Storage**
- `ONTOLOGY_FILES_DIR` - Where generated .ttl files are stored (default: `/app/storage/ontology_files`)

**Rate Limiting**
- Not env-configurable: hardcoded in `auth_service.py` as max 5 failed login attempts per
  15 minutes per IP (enforced via `audit_log` queries)

**Logging**
- `LOG_LEVEL` - Log level (default: `INFO`)
- `LOG_FORMAT` - Log format (default: `json`)

## Authentication

### Login Flow

1. `POST /api/v1/auth/login` with `{email, password}` → returns `access_token`, `refresh_token`, `user`
2. Include `Authorization: Bearer {access_token}` in all protected requests
3. Before access token expires, call `POST /api/v1/auth/refresh` with `{current_token: refresh_token}`
4. `POST /api/v1/auth/signup` for self-registration — auto-generates tokens

### Roles

- `admin` — full access including company management, ontology loading/generation, all audit logs
- `user` — access to their company's documents, mappings, and own audit logs

Admins belonging to the `System` company additionally get access to `/api/v1/users` (list users,
change roles) — this is enforced separately from the plain `admin` check.

### Default Seed

On first startup, `main.py` checks for `admin@admin.com`. If absent, it creates a `System` company and the admin user. Change the password immediately in production.

## Features

### Company Data Isolation
- Every document-scoped route resolves the target resource through `require_document_access`
  (`app/api/deps.py`) before calling the service layer
- It fetches the resource once and compares its `company_id` against the caller's; a mismatch (or
  a non-existent ID) returns a `404` rather than leaking existence or content
- `admin` users bypass the ownership check; regular users only ever see their own company's data
- Applied to documents, document versions, and document export; audit logs are scoped the same way
  via a join on `User.company_id`

### Document Versioning
- Immutable version chain via `previous_history_id` linked list
- No JSON snapshot is stored per version — each save inserts fresh, version-scoped rows into
  `pca_rdl_ontology` / `pca_rdl_quality` / `pca_rdl_potential` / `company_mapping_quality` /
  `company_mapping_potential` (all tagged with `document_history_id`), and the canonical
  `Ontologydata` JSON returned by the API is rebuilt from those tables on every read
  (`DocumentService._build_content_json_from_db`, `build_export_json`) — never cached
- `ontology_version` stamps the PCA RDL version at save time for reproducibility
- Company-scoped: users only see their company's documents
- Soft delete via `status='archived'`

### Ontology Integration
- PCA RDL ontology loaded into GraphDB via multipart file upload
- SPARQL queries expose: all equipment classes, quality properties, activity properties
- Named graph support: core PCA RDL + custom company-specific ontologies
- Ontology Builder: admin can select PCA classes + map qualities/activities and generate a `.ttl` file

### Multi-Layer Validation Pipeline (`POST /api/v1/validation/validate`)
1. **Completeness** (`completeness`) — mapped rows must have `internalName`, `internalUri`, `internalUnit` (quality), `returnType` (activity)
2. **IRI Syntax** (`iri_syntax`) — RFC 3987 conformance of every URI field in the document
3. **Term Existence** (`term_existence`) — SPARQL check that every well-formed URI (class, `pcaUri`, `uom`, `internalUri`) exists in the knowledge graph. Internal URIs resolve only once the company's own ontology is loaded into a named graph; until then they are reported as errors
4. **Class–Property Applicability** (`applicability`) — checks that each quality/activity (`pcaUri` and `internalUri`) is defined as applicable to the chosen PCA class via `owl:someValuesFrom`

The response is keyed by the names in parentheses, in that order, and also carries per-section
error/warning counts plus per-row violation details.

### Property Mapping
- Quality mappings: company internal name + URI + data type + unit type mapped to a PCA quality property
- Potential/activity mappings: company internal name + URI + return type mapped to a PCA activity property
- Each mapping row is stamped with `create_by` / `create_dt` when a document version is saved
- `POST /api/v1/validation/{document_version_id}/validate-inline` lets the editor validate a row
  (name/URI/data-type/unit) against format and completeness rules before the document is saved,
  without running the full 4-layer pipeline

### Cross-Company Comparison
- `GET /my-classes` — PCA RDL classes the caller's company has mapped, with the document versions
  that include each class
- `GET /class-versions` — another company's document versions for a given class, to populate the
  comparison-side version picker
- `GET /version-class-data` — quality/activity mapping data for one specific (document version,
  class) pair
- `POST /export` — CSV export scoped to the exact (company, document version, class) selections the
  caller passes in, grouped by class and matched by PCA property URI across companies

### Audit Logging
- Every significant action logged to `audit_log` with action_type, log_type (success/error/info), entity, IP address
- Filterable by user, action type, log type, entity, and date range
- Admins can view all company audit logs; users see their own

## Development

### Services Pattern
- Each service is a class with `@staticmethod` methods
- Services receive `db: Session` as first argument (dependency-injected at route level)
- Async methods used for GraphDB I/O (`await OntologyService.*`)
- Sync methods used for PostgreSQL operations

### Error Handling
- FastAPI HTTP exceptions propagate from services to routes
- Routes catch all exceptions and return 500 if unexpected
- Detailed logging at DEBUG/WARNING/ERROR levels

### Testing

```bash
pytest app/tests/ -v
# With coverage:
pytest app/tests/ --cov=app --cov-report=term-missing -v
```

Tests are located in `app/tests/` (`pytest.ini` already sets `testpaths = app/tests`, so a bare `pytest` works too).

### Logging

Configured via `app/infrastructure/logging.py`. Log level controlled by `LOG_LEVEL` env var.

## Deployment

### Docker Build

```bash
docker build -t arrow-mapper-backend:latest .
```

### Docker Compose

```bash
docker-compose up -d
```

### Health Check

```
GET /health  →  {"status": "ok"}
```

## Troubleshooting

### Database Connection Errors

```bash
docker-compose logs postgres
# Verify DATABASE_URL in .env matches docker-compose service credentials
```

### GraphDB Connection Errors

```bash
curl http://graphdb:7200/rest/health
# Verify PCA_RDL_REPOSITORY name exists in GraphDB
```

### Rate Limiting

Login is rate-limited to 5 failed attempts per IP per 15 minutes. Rate limit state is stored in `audit_log`. To reset:

```sql
DELETE FROM audit_log 
WHERE action_type = 'USER_LOGIN' AND log_type = 'error'
AND create_dt >= NOW() - INTERVAL '15 minutes';
```

## API Documentation

Full OpenAPI documentation available at `/docs` (Swagger UI) and `/redoc` (ReDoc).

## License

Proprietary — ArrowMapper

## Support

For issues or questions, contact the development team.
