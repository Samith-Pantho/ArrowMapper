import pytest
import asyncio
from sqlalchemy import create_engine, StaticPool
from sqlalchemy.orm import sessionmaker, Session
from fastapi.testclient import TestClient
from typing import Generator

from app.main import app
from app.infrastructure.database import get_db
from app.models.base import BaseModel
from app.models.models import Company, User
from app.shared.auth_utils import hash_password
from datetime import datetime, timedelta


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
        id="test-company-id",
        name="Test Company",
        industry="Technology",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    test_db.add(company)
    test_db.commit()
    test_db.refresh(company)
    return company


@pytest.fixture(scope="function")
def test_user(test_db: Session, test_company: Company) -> User:
    """Create test user."""
    user = User(
        id="test-user-id",
        email="test@example.com",
        password_hash=hash_password("test_password_123"),
        first_name="Test",
        last_name="User",
        company_id=test_company.id,
        is_active=True,
        role="user",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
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
    
    app.dependency_overrides[get_db] = override_get_db
    
    client = TestClient(app)
    yield client
    
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def access_token(test_user: User):
    """Generate test access token."""
    from app.shared.auth_utils import create_access_token
    
    token_data = {
        "user_id": test_user.id,
        "company_id": test_user.company_id,
        "email": test_user.email,
        "role": test_user.role
    }
    
    return create_access_token(token_data)


@pytest.fixture(scope="function")
def refresh_token(test_user: User):
    """Generate test refresh token."""
    from app.shared.auth_utils import create_refresh_token
    
    token_data = {
        "user_id": test_user.id,
        "type": "refresh"
    }
    
    return create_refresh_token(token_data)


@pytest.fixture(scope="function")
def auth_headers(access_token: str):
    """Create authorization headers with access token."""
    return {"Authorization": f"Bearer {access_token}"}
