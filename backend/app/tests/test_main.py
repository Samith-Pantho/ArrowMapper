import asyncio
import logging

import pytest
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient

from app.main import app, lifespan, seed_admin_user
from app.models.models import User, Company


class TestSeedAdminUser:
    """app.main.seed_admin_user"""

    def test_seed_admin_user_creates_admin(self, test_db: Session, monkeypatch):
        def fake_get_db():
            yield test_db

        monkeypatch.setattr("app.main.get_db", fake_get_db)

        seed_admin_user()

        admin = test_db.query(User).filter(User.email == "admin@admin.com").first()
        assert admin is not None
        assert admin.role == "admin"

        system_company = test_db.query(Company).filter(Company.company_name == "System").first()
        assert system_company is not None
        assert admin.company_id == system_company.company_id

    def test_seed_admin_user_reuses_existing_system_company(self, test_db: Session, monkeypatch):
        """A pre-existing 'System' company (e.g. from a prior seed) is reused
        rather than recreated when only the admin user is missing."""
        existing_company = Company(
            company_name="System", contact_email="admin@admin.com", status="active",
        )
        test_db.add(existing_company)
        test_db.commit()
        test_db.refresh(existing_company)
        # seed_admin_user() closes the injected session in its `finally`, which
        # detaches this object — capture the id before calling it.
        existing_company_id = existing_company.company_id

        def fake_get_db():
            yield test_db

        monkeypatch.setattr("app.main.get_db", fake_get_db)

        seed_admin_user()

        companies = test_db.query(Company).filter(Company.company_name == "System").all()
        assert len(companies) == 1

        admin = test_db.query(User).filter(User.email == "admin@admin.com").first()
        assert admin is not None
        assert admin.company_id == existing_company_id

    def test_seed_admin_user_skips_existing(self, test_db: Session, test_company: Company, monkeypatch):
        from app.shared.auth_utils import hash_password

        existing = User(
            email="admin@admin.com", password_hash=hash_password("admin"),
            full_name="Admin User", company_id=test_company.company_id,
            role="admin", status="active",
        )
        test_db.add(existing)
        test_db.commit()

        def fake_get_db():
            yield test_db

        monkeypatch.setattr("app.main.get_db", fake_get_db)

        seed_admin_user()

        admins = test_db.query(User).filter(User.email == "admin@admin.com").all()
        assert len(admins) == 1

    def test_seed_admin_user_handles_exception(self, monkeypatch, caplog):
        """Any failure while seeding (e.g. a DB error) must be logged, not raised,
        so a broken seed never blocks application startup."""
        class BoomDB:
            def query(self, *args, **kwargs):
                raise RuntimeError("boom")

            def close(self):
                pass

        def fake_get_db():
            yield BoomDB()

        monkeypatch.setattr("app.main.get_db", fake_get_db)

        with caplog.at_level(logging.ERROR):
            seed_admin_user()

        assert "Failed to seed admin user" in caplog.text


class TestLifespan:
    """app.main.lifespan"""

    @pytest.mark.asyncio
    async def test_lifespan_runs_startup_and_shutdown(self, monkeypatch):
        calls = []
        monkeypatch.setattr("app.main.setup_logging", lambda: calls.append("setup_logging"))
        monkeypatch.setattr("app.main.init_db", lambda: calls.append("init_db"))
        monkeypatch.setattr("app.main.seed_admin_user", lambda: calls.append("seed_admin_user"))

        async with lifespan(app):
            assert calls == ["setup_logging", "init_db", "seed_admin_user"]

        # No extra calls happen on the shutdown side; lifespan only logs.
        assert calls == ["setup_logging", "init_db", "seed_admin_user"]

    @pytest.mark.asyncio
    async def test_lifespan_closes_the_shared_graphdb_client_on_shutdown(self, monkeypatch):
        from unittest.mock import AsyncMock

        closed = AsyncMock()
        monkeypatch.setattr("app.main.setup_logging", lambda: None)
        monkeypatch.setattr("app.main.init_db", lambda: None)
        monkeypatch.setattr("app.main.seed_admin_user", lambda: None)
        monkeypatch.setattr("app.main.graphdb_client.aclose", closed)

        async with lifespan(app):
            closed.assert_not_awaited()

        closed.assert_awaited_once()


class TestRootAndHealth:
    """app.main root and health endpoints"""

    def test_root_endpoint(self, test_client: TestClient):
        response = test_client.get("/")

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "ArrowMapper API"
        assert data["health"] == "/health"

    def test_health_endpoint(self, test_client: TestClient):
        response = test_client.get("/health")

        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestConftestEventLoopFixture:
    """conftest.py's session-scoped `event_loop` fixture.

    pytest-asyncio only builds/tears down this fixture when a test explicitly
    requests it by name — none of the other async tests in the suite do, so its
    body was otherwise never exercised. Requesting it here directly drives its
    `yield`/`loop.close()` lifecycle."""

    @pytest.mark.asyncio
    async def test_event_loop_fixture_provides_a_loop(self, event_loop):
        assert isinstance(event_loop, asyncio.AbstractEventLoop)
        assert not event_loop.is_closed()
