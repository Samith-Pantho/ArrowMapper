import pytest
import asyncio
from sqlalchemy import create_engine, StaticPool
from sqlalchemy.orm import sessionmaker, Session
from fastapi.testclient import TestClient

from app.main import app
from app.infrastructure.database import get_db
from app.models.base import BaseModel
from app.models.models import Company, User
from app.shared.auth_utils import hash_password
from app.shared.time_utils import utcnow


# Use in-memory SQLite for testing
TEST_SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="function")
def test_db():
    """Create test database session."""
    engine = create_engine(
        TEST_SQLALCHEMY_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    
    # Create tables
    BaseModel.metadata.create_all(bind=engine)
    
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    db = SessionLocal()
    
    yield db
    
    db.close()
    engine.dispose()


@pytest.fixture(scope="function")
def test_company(test_db: Session) -> Company:
    """Create test company."""
    company = Company(
        company_name="Test Company",
        contact_email="contact@testcompany.com",
        status="active",
        created_at=utcnow(),
        updated_at=utcnow()
    )
    test_db.add(company)
    test_db.commit()
    test_db.refresh(company)
    return company


@pytest.fixture(scope="function")
def test_user(test_db: Session, test_company: Company) -> User:
    """Create test user."""
    user = User(
        email="test@example.com",
        password_hash=hash_password("test_password_123"),
        full_name="Test User",
        company_id=test_company.company_id,
        status="active",
        role="user",
        created_at=utcnow(),
        updated_at=utcnow()
    )
    test_db.add(user)
    test_db.commit()
    test_db.refresh(user)
    return user


@pytest.fixture(scope="function")
def test_client(test_db: Session) -> TestClient:
    """Create test FastAPI client."""
    def override_get_db():
        try:
            yield test_db
        finally:
            pass

    # Two distinct get_db callables exist in the codebase (app.infrastructure.database.get_db,
    # used by auth routes, and app.api.deps.get_db, used by most other routers) — both must be
    # overridden or routes on the second one fall through to the real database configuration.
    from app.api.deps import get_db as deps_get_db

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[deps_get_db] = override_get_db

    client = TestClient(app)
    yield client

    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def access_token(test_user: User):
    """Generate test access token."""
    from app.shared.auth_utils import create_access_token

    # get_current_user reads the subject claim ("sub") to resolve the user.
    token_data = {
        "sub": test_user.user_id,
        "company_id": test_user.company_id,
        "role": test_user.role
    }

    return create_access_token(token_data)


@pytest.fixture(scope="function")
def refresh_token(test_user: User):
    """Generate test refresh token."""
    from app.shared.auth_utils import create_refresh_token

    token_data = {
        "sub": test_user.user_id
    }

    return create_refresh_token(token_data)


@pytest.fixture(scope="function")
def auth_headers(access_token: str):
    """Create authorization headers with access token."""
    return {"Authorization": f"Bearer {access_token}"}
