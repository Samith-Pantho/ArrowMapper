"""Coverage-focused tests for app/api/routes/company.py — branches (permission-denied,
not-found, service errors) not already exercised by app/tests/integration/test_api.py.
"""
import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.models import Company, User
from app.shared.auth_utils import hash_password, create_access_token
from app.services.company_service import CompanyService
import app.api.routes.company as company_routes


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


class TestCompanyRoutes:
    def test_list_companies_error(self, test_client: TestClient, test_db: Session):
        company = _make_company(test_db, "List Err Co")
        admin = _make_user(test_db, company, role="admin")

        with patch.object(CompanyService, "get_companies", side_effect=Exception("boom")):
            response = test_client.get("/api/v1/companies/", headers=_headers_for(admin))

        assert response.status_code == 500

    def test_create_company_blank_name(self, test_client: TestClient, test_db: Session):
        company = _make_company(test_db, "Blank Name Co")
        admin = _make_user(test_db, company, role="admin")

        response = test_client.post(
            "/api/v1/companies/", headers=_headers_for(admin),
            json={"company_name": "   "},
        )

        assert response.status_code == 400
        assert response.json()["detail"] == "Company name is required"

    def test_create_company_error_after_creation(self, test_client: TestClient, test_db: Session):
        """log_audit is mocked to fail on its first (success-path) call and succeed on
        its second (error-path) call, so the except block runs with `company` already
        bound — exercising the 500 branch without the un-guarded HTTPException/None
        access bug elsewhere in this file."""
        company = _make_company(test_db, "Create Err Co")
        admin = _make_user(test_db, company, role="admin")

        with patch.object(company_routes, "log_audit", side_effect=[Exception("audit boom"), None]):
            response = test_client.post(
                "/api/v1/companies/", headers=_headers_for(admin),
                json={"company_name": "Will Fail Co"},
            )

        assert response.status_code == 500
        assert "audit boom" in response.json()["detail"]

    def test_create_company_httpexception_passthrough(self, test_client: TestClient, test_db: Session):
        """If CompanyService.create_company itself raises an HTTPException (e.g. a
        future duplicate-name conflict check), the route's `except HTTPException:
        raise` guard must pass it through unchanged instead of the bare `except
        Exception` below re-wrapping it as a 500."""
        from fastapi import HTTPException

        company = _make_company(test_db, "Create Conflict Co")
        admin = _make_user(test_db, company, role="admin")

        with patch.object(
            CompanyService, "create_company",
            side_effect=HTTPException(status_code=409, detail="Company name already exists"),
        ):
            response = test_client.post(
                "/api/v1/companies/", headers=_headers_for(admin),
                json={"company_name": "Duplicate Co"},
            )

        assert response.status_code == 409
        assert response.json()["detail"] == "Company name already exists"

    def test_get_company_not_authorized(self, test_client: TestClient, test_db: Session, test_company):
        other_company = _make_company(test_db, "Other Co")
        other_user = _make_user(test_db, other_company, role="user")

        response = test_client.get(
            f"/api/v1/companies/{test_company.company_id}", headers=_headers_for(other_user),
        )

        assert response.status_code == 403

    def test_get_company_success_own_company(self, test_client: TestClient, auth_headers, test_company):
        response = test_client.get(
            f"/api/v1/companies/{test_company.company_id}", headers=auth_headers,
        )

        assert response.status_code == 200
        assert response.json()["company_id"] == test_company.company_id

    def test_get_company_not_found(self, test_client: TestClient, test_db: Session):
        company = _make_company(test_db, "Getter Co")
        admin = _make_user(test_db, company, role="admin")

        response = test_client.get(
            "/api/v1/companies/does-not-exist", headers=_headers_for(admin),
        )

        assert response.status_code == 404

    def test_get_company_error(self, test_client: TestClient, test_db: Session, test_company):
        with patch.object(CompanyService, "get_company", side_effect=Exception("boom")):
            response = test_client.get(
                f"/api/v1/companies/{test_company.company_id}",
                headers=_headers_for(_make_user(test_db, test_company, role="admin")),
            )

        assert response.status_code == 500

    def test_update_company_no_fields(self, test_client: TestClient, test_db: Session, test_company):
        admin = _make_user(test_db, test_company, role="admin")

        response = test_client.put(
            f"/api/v1/companies/{test_company.company_id}", headers=_headers_for(admin),
            json={},
        )

        assert response.status_code == 400
        assert response.json()["detail"] == "No fields to update"

    def test_update_company_not_found(self, test_client: TestClient, test_db: Session):
        """CompanyService.update_company returning None makes the route raise
        HTTPException(404), which the route's `except HTTPException: raise` guard
        passes straight through instead of letting the bare `except Exception`
        below it re-catch and mangle it."""
        company = _make_company(test_db, "Update Missing Co")
        admin = _make_user(test_db, company, role="admin")

        response = test_client.put(
            "/api/v1/companies/does-not-exist", headers=_headers_for(admin),
            json={"company_name": "New Name"},
        )

        assert response.status_code == 404
        assert response.json()["detail"] == "Company not found"

    def test_update_company_error_after_update(self, test_client: TestClient, test_db: Session, test_company):
        admin = _make_user(test_db, test_company, role="admin")

        with patch.object(company_routes, "log_audit", side_effect=[Exception("audit boom"), None]):
            response = test_client.put(
                f"/api/v1/companies/{test_company.company_id}", headers=_headers_for(admin),
                json={"company_name": "Renamed Again"},
            )

        assert response.status_code == 500
        assert "audit boom" in response.json()["detail"]

    def test_delete_company_not_found(self, test_client: TestClient, test_db: Session):
        """CompanyService.get_company returns None -> the route's `if not company`
        branch raises HTTPException(404), which the route's `except HTTPException:
        raise` guard passes straight through."""
        company = _make_company(test_db, "Deleter Co")
        admin = _make_user(test_db, company, role="admin")

        response = test_client.delete(
            "/api/v1/companies/does-not-exist", headers=_headers_for(admin),
        )

        assert response.status_code == 404
        assert response.json()["detail"] == "Company not found"

    def test_delete_company_deleted_false(self, test_client: TestClient, test_db: Session, test_company):
        """CompanyService.delete_company returning False (company found but the
        delete itself reports failure) hits the second not-found raise, which the
        route's `except HTTPException: raise` guard passes straight through as 404."""
        admin = _make_user(test_db, test_company, role="admin")

        with patch.object(CompanyService, "delete_company", return_value=False):
            response = test_client.delete(
                f"/api/v1/companies/{test_company.company_id}", headers=_headers_for(admin),
            )

        assert response.status_code == 404
        assert response.json()["detail"] == "Company not found"

    def test_delete_company_error_after_delete(self, test_client: TestClient, test_db: Session, test_company):
        admin = _make_user(test_db, test_company, role="admin")

        with patch.object(company_routes, "log_audit", side_effect=[Exception("audit boom"), None]):
            response = test_client.delete(
                f"/api/v1/companies/{test_company.company_id}", headers=_headers_for(admin),
            )

        assert response.status_code == 500
        assert "audit boom" in response.json()["detail"]
