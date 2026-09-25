"""Coverage-focused tests for app/api/routes/audit.py — branches (permission-denied,
service errors) not already exercised by app/tests/integration/test_api.py.
"""
import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.models import Company, User
from app.shared.auth_utils import hash_password, create_access_token


def _make_company(db: Session, name: str = "Extra Co") -> Company:
    company = Company(company_name=name, status="active")
    db.add(company)
    db.commit()
    db.refresh(company)
    return company


def _make_user(db: Session, company: Company, role: str = "user") -> User:
    user = User(
        company_id=company.company_id,
        email=f"{role}-{uuid.uuid4().hex[:8]}@example.com",
        password_hash=hash_password("test_password_123"),
        full_name=f"{role.title()} User",
        role=role,
        status="active",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _headers_for(user: User) -> dict:
    token = create_access_token({"sub": user.user_id, "company_id": user.company_id, "role": user.role})
    return {"Authorization": f"Bearer {token}"}


def _fail_query_after_auth(db: Session, skip: int = 1):
    original_query = db.query
    state = {"n": 0}

    def _flaky(*args, **kwargs):
        state["n"] += 1
        if state["n"] > skip:
            raise Exception("boom")
        return original_query(*args, **kwargs)

    return _flaky


class TestAuditRoutes:
    def test_get_audit_users_admin_success(self, test_client: TestClient, test_db: Session, test_user):
        company = _make_company(test_db, "Audit Users Co")
        admin = _make_user(test_db, company, role="admin")

        response = test_client.get("/api/v1/audit/users", headers=_headers_for(admin))

        assert response.status_code == 200
        data = response.json()
        assert any(u["user_id"] == test_user.user_id for u in data)

    def test_get_audit_users_forbidden_for_non_admin(self, test_client: TestClient, auth_headers):
        response = test_client.get("/api/v1/audit/users", headers=auth_headers)

        assert response.status_code == 403

    def test_get_audit_users_error(self, test_client: TestClient, test_db: Session):
        company = _make_company(test_db, "Audit Users Err Co")
        admin = _make_user(test_db, company, role="admin")

        with patch.object(test_db, "query", side_effect=_fail_query_after_auth(test_db)):
            response = test_client.get("/api/v1/audit/users", headers=_headers_for(admin))

        assert response.status_code == 500

    def test_get_audit_logs_with_filters(self, test_client: TestClient, test_db: Session, auth_headers, test_user):
        from app.services.audit_service import log_audit

        log_audit(
            test_db,
            user_id=test_user.user_id,
            action_type="DOCUMENT_CREATE",
            entity_type="document",
            entity_id="doc-123",
            log_type="success",
            details={"document_name": "X"},
            ip_address="127.0.0.1",
        )

        response = test_client.get(
            "/api/v1/audit",
            headers=auth_headers,
            params={
                "entity_id": "doc-123",
                "action_type": "DOCUMENT_CREATE",
                "log_type": "success",
                "user_id": test_user.user_id,
                "from_date": "2000-01-01",
                "to_date": "2999-01-01",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        assert any(log["actionType"] == "DOCUMENT_CREATE" for log in data["logs"])

    def test_get_audit_logs_admin_sees_all_companies(self, test_client: TestClient, test_db: Session):
        """An admin's query skips the company-scoping join/filter entirely,
        unlike a regular user's."""
        company = _make_company(test_db, "Audit Logs Admin Co")
        admin = _make_user(test_db, company, role="admin")

        response = test_client.get("/api/v1/audit", headers=_headers_for(admin))

        assert response.status_code == 200

    def test_get_audit_logs_error(self, test_client: TestClient, test_db: Session, auth_headers):
        with patch.object(test_db, "query", side_effect=_fail_query_after_auth(test_db)):
            response = test_client.get("/api/v1/audit", headers=auth_headers)

        assert response.status_code == 500
