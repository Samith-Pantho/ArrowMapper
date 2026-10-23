import pytest
from datetime import timedelta
from fastapi import HTTPException
from jose import jwt
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_admin_user, get_system_admin_user, get_db
from app.infrastructure.settings import settings
from app.models.models import Company, User
from app.shared.auth_utils import create_access_token, create_refresh_token, hash_password

PASSWORD = "test_password_123"


def _make_company(db: Session, name: str) -> Company:
    company = Company(company_name=name, status="active")
    db.add(company)
    db.commit()
    db.refresh(company)
    return company


def _make_user(db: Session, company: Company, role: str = "user", status: str = "active") -> User:
    user = User(
        company_id=company.company_id, email=f"{role}@example.com",
        password_hash=hash_password(PASSWORD), full_name="Test User",
        role=role, status=status,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _token_for(user: User, expires_delta: timedelta = None) -> str:
    return create_access_token({"sub": user.user_id}, expires_delta=expires_delta)


class TestGetDb:
    """deps.get_db"""

    def test_get_db_yields_session_and_closes_it(self):
        """get_db() is a plain generator (not wired through FastAPI's DI here), so it
        can be driven directly: advancing it yields a Session, and advancing past the
        yield runs the `finally: db.close()` cleanup."""
        gen = get_db()
        db = next(gen)
        assert isinstance(db, Session)

        with pytest.raises(StopIteration):
            next(gen)


class TestGetCurrentUser:
    """deps.get_current_user"""

    @pytest.mark.asyncio
    async def test_get_current_user_token_missing_sub_claim(self, test_db: Session):
        """A token that decodes successfully but carries no 'sub' claim must be
        rejected explicitly (as opposed to failing JWTError decoding)."""
        token = jwt.encode({"foo": "bar"}, settings.secret_key, algorithm=settings.algorithm)

        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(db=test_db, token=token)
        assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_get_current_user_rejects_refresh_token(self, test_db: Session):
        """A valid refresh token for an active user must not authorise ordinary
        requests; only /auth/refresh accepts it."""
        company = _make_company(test_db, "Company A")
        user = _make_user(test_db, company)
        token = create_refresh_token({"sub": user.user_id})

        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(db=test_db, token=token)
        assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_get_current_user_rejects_untyped_token(self, test_db: Session):
        """A correctly signed token without type='access' is rejected."""
        company = _make_company(test_db, "Company A")
        user = _make_user(test_db, company)
        token = jwt.encode({"sub": user.user_id}, settings.secret_key, algorithm=settings.algorithm)

        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(db=test_db, token=token)
        assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_get_current_user_valid_token(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        user = _make_user(test_db, company)
        token = _token_for(user)

        result = await get_current_user(db=test_db, token=token)

        assert result.user_id == user.user_id

    def test_get_current_user_no_token(self, test_client):
        """Missing Authorization header is rejected by oauth2_scheme before
        get_current_user's own body runs — exercised at the route level."""
        response = test_client.get("/api/v1/ontology/status")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_get_current_user_invalid_token(self, test_db: Session):
        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(db=test_db, token="garbage.not.a.jwt")
        assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_get_current_user_expired_token(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        user = _make_user(test_db, company)
        token = _token_for(user, expires_delta=timedelta(seconds=-10))

        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(db=test_db, token=token)
        assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_get_current_user_user_not_found(self, test_db: Session):
        token = create_access_token({"sub": "nonexistent-user-id"})

        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(db=test_db, token=token)
        assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_get_current_user_inactive_user(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        user = _make_user(test_db, company, status="inactive")
        token = _token_for(user)

        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(db=test_db, token=token)
        assert exc_info.value.status_code == 400


class TestGetAdminUser:
    """deps.get_admin_user"""

    @pytest.mark.asyncio
    async def test_get_admin_user_is_admin(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        user = _make_user(test_db, company, role="admin")

        result = await get_admin_user(current_user=user)

        assert result.user_id == user.user_id

    @pytest.mark.asyncio
    async def test_get_admin_user_not_admin(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        user = _make_user(test_db, company, role="user")

        with pytest.raises(HTTPException) as exc_info:
            await get_admin_user(current_user=user)
        assert exc_info.value.status_code == 403


class TestGetSystemAdminUser:
    """deps.get_system_admin_user"""

    @pytest.mark.asyncio
    async def test_get_system_admin_system_company(self, test_db: Session):
        company = _make_company(test_db, "System")
        user = _make_user(test_db, company, role="admin")

        result = await get_system_admin_user(current_user=user)

        assert result.user_id == user.user_id

    @pytest.mark.asyncio
    async def test_get_system_admin_wrong_company(self, test_db: Session):
        company = _make_company(test_db, "Other Company")
        user = _make_user(test_db, company, role="admin")

        with pytest.raises(HTTPException) as exc_info:
            await get_system_admin_user(current_user=user)
        assert exc_info.value.status_code == 403
