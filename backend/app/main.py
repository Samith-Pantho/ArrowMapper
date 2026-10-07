import logging
import uuid
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.infrastructure.settings import settings
from app.infrastructure.logging import setup_logging
from app.infrastructure.database import init_db, get_db
from app.infrastructure.graphdb import graphdb_client
from app.infrastructure.graphdb_bootstrap import provision_graphdb

logger = logging.getLogger(__name__)


def seed_admin_user():
    """Ensure a default admin user and company exist on startup."""
    try:
        db = next(get_db())
        from app.models.models import User, Company
        from app.shared.auth_utils import hash_password

        # Check if admin already exists
        admin = db.query(User).filter(User.email == "admin@admin.com").first()
        if admin:
            logger.info("Admin user already exists — skipping seed.")
            return

        # Ensure a default system company exists
        system_company = db.query(Company).filter(Company.company_name == "System").first()
        if not system_company:
            system_company = Company(
                company_id=str(uuid.uuid4()),
                company_name="System",
                contact_email="admin@admin.com",
                contact_phone="",
                status="active"
            )
            db.add(system_company)
            db.commit()
            db.refresh(system_company)
            logger.info(f"Created default System company: {system_company.company_id}")

        # Create admin user
        admin_user = User(
            user_id=str(uuid.uuid4()),
            company_id=system_company.company_id,
            email="admin@admin.com",
            full_name="Admin User",
            password_hash=hash_password("admin"),
            role="admin",
            status="active"
        )
        db.add(admin_user)
        db.commit()
        logger.info("Default admin user created")
    except Exception as e:
        logger.error(f"Failed to seed admin user: {e}")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    # Startup
    setup_logging()
    init_db()
    seed_admin_user()
    await provision_graphdb()
    logger.info("ArrowMapper API started successfully.")
    yield
    # Shutdown
    await graphdb_client.aclose()
    logger.info("ArrowMapper API shutting down.")


app = FastAPI(
    title="ArrowMapper API",
    description="Ontology-driven document template management system",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware — origins come from CORS_ORIGINS (default "*")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


from app.api.routes import auth, documents, ontology, validation, comparison, company, audit, users

# Include routers
app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(ontology.router)
app.include_router(validation.router)
app.include_router(comparison.router)
app.include_router(company.router)
app.include_router(audit.router)
app.include_router(users.router)


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "ArrowMapper API",
        "version": "1.0.0",
        "description": "Ontology-driven document template management system",
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":  # pragma: no cover - process entrypoint, not exercised by the test suite
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.server_host,
        port=settings.server_port,
        reload=settings.environment == "development",
        log_level=settings.log_level.lower()
    )
