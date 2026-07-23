"""Coverage-focused tests for app/api/routes/users.py — branches (permission-denied,
not-found, service errors) not already exercised by app/tests/integration/test_api.py.
"""
import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.models import Company, User
from app.shared.auth_utils import hash_password, create_access_token
from app.services.user_service import UserService


def _make_company(db: Session, name: str = "Extra Co 2") -> Company:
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


class TestUsersRoutes:

    def test_list_users_requires_system_admin(self, test_client: TestClient, test_db: Session):
        company = _make_company(test_db)
        admin = _make_user(test_db, company, role="admin")  # admin, but not System company

        response = test_client.get("/api/v1/users/", headers=_headers_for(admin))

        assert response.status_code == 403

    def test_list_users_error(self, test_client: TestClient, test_db: Session):
        system_company = _make_company(test_db, "System")
        sys_admin = _make_user(test_db, system_company, role="admin")

        with patch.object(UserService, "get_users", side_effect=RuntimeError("db down")):
            response = test_client.get("/api/v1/users/", headers=_headers_for(sys_admin))

        assert response.status_code == 500
        assert "db down" in response.json()["detail"]

    def test_list_users_with_search_and_pagination(self, test_client: TestClient, test_db: Session, test_user):
        system_company = _make_company(test_db, "System")
        sys_admin = _make_user(test_db, system_company, role="admin")

        response = test_client.get(
            "/api/v1/users/",
            headers=_headers_for(sys_admin),
            params={"search": test_user.full_name, "company_id": test_user.company_id, "skip": 0, "limit": 5},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1

    def test_update_role_invalid_role_value(self, test_client: TestClient, test_db: Session, test_user):
        system_company = _make_company(test_db, "System")
        sys_admin = _make_user(test_db, system_company, role="admin")

        response = test_client.patch(
            f"/api/v1/users/{test_user.user_id}/role",
            headers=_headers_for(sys_admin),
            json={"role": "superuser"},
        )

        assert response.status_code == 422

    def test_update_own_role_forbidden(self, test_client: TestClient, test_db: Session):
        system_company = _make_company(test_db, "System")
        sys_admin = _make_user(test_db, system_company, role="admin")

        response = test_client.patch(
            f"/api/v1/users/{sys_admin.user_id}/role",
            headers=_headers_for(sys_admin),
            json={"role": "user"},
        )

        assert response.status_code == 400
        assert "cannot change your own role" in response.json()["detail"]

    def test_update_role_user_not_found(self, test_client: TestClient, test_db: Session):
        system_company = _make_company(test_db, "System")
        sys_admin = _make_user(test_db, system_company, role="admin")

        response = test_client.patch(
            f"/api/v1/users/{uuid.uuid4()}/role",
            headers=_headers_for(sys_admin),
            json={"role": "admin"},
        )

        assert response.status_code == 404
        assert response.json()["detail"] == "User not found"

    def test_update_role_unexpected_exception(self, test_client: TestClient, test_db: Session, test_user):
        system_company = _make_company(test_db, "System")
        sys_admin = _make_user(test_db, system_company, role="admin")

        with patch.object(UserService, "update_role", side_effect=RuntimeError("db down")):
            response = test_client.patch(
                f"/api/v1/users/{test_user.user_id}/role",
                headers=_headers_for(sys_admin),
                json={"role": "admin"},
            )

        assert response.status_code == 500
        assert "db down" in response.json()["detail"]

    def test_update_role_requires_system_admin(self, test_client: TestClient, test_db: Session, test_user):
        company = _make_company(test_db)
        admin = _make_user(test_db, company, role="admin")  # not System company

        response = test_client.patch(
            f"/api/v1/users/{test_user.user_id}/role",
            headers=_headers_for(admin),
            json={"role": "admin"},
        )

        assert response.status_code == 403
