import pytest
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.models import Company, User
from app.shared.auth_utils import hash_password, create_access_token
from app.infrastructure.graphdb import graphdb_client


def _make_company(db: Session, name: str = "Extra Co") -> Company:
    company = Company(company_name=name, status="active")
    db.add(company)
    db.commit()
    db.refresh(company)
    return company


def _make_user(db: Session, company: Company, role: str = "user") -> User:
    import uuid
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


class TestAuthEndpoints:
    """Integration tests for authentication endpoints."""

    def test_login_success(self, test_client: TestClient, test_user):
        """Test successful login."""
        response = test_client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user.email,
                "password": "test_password_123"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert "user" in data
        assert data["user"]["email"] == test_user.email

    def test_login_invalid_credentials(self, test_client: TestClient, test_user):
        """Test login with invalid credentials."""
        response = test_client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user.email,
                "password": "wrong_password"
            }
        )

        assert response.status_code == 401

    def test_login_missing_fields(self, test_client: TestClient):
        """Test login with missing required fields."""
        response = test_client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com"}  # Missing password
        )

        assert response.status_code == 422  # Validation error

    def test_refresh_token(self, test_client: TestClient, refresh_token):
        """Test token refresh."""
        response = test_client.post(
            "/api/v1/auth/refresh",
            json={"current_token": refresh_token}
        )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data


class TestDocumentEndpoints:
    """Integration tests for document endpoints."""

    def test_create_document(self, test_client: TestClient, auth_headers):
        """Test document creation."""
        response = test_client.post(
            "/api/v1/documents",
            headers=auth_headers,
            json={"document_name": "Test Document"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["document_name"] == "Test Document"
        assert "document_id" in data

    def test_create_document_unauthorized(self, test_client: TestClient):
        """Test document creation without auth."""
        response = test_client.post(
            "/api/v1/documents",
            json={"document_name": "Test Document"}
        )

        assert response.status_code == 401

    def test_get_documents_list(self, test_client: TestClient, auth_headers):
        """Test listing documents."""
        create_response = test_client.post(
            "/api/v1/documents",
            headers=auth_headers,
            json={"document_name": "List Test"}
        )
        assert create_response.status_code == 200

        response = test_client.get(
            "/api/v1/documents",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert len(data["items"]) > 0

    def test_get_document(self, test_client: TestClient, auth_headers):
        """Test getting a specific document."""
        create_response = test_client.post(
            "/api/v1/documents",
            headers=auth_headers,
            json={"document_name": "Get Test"}
        )
        doc_id = create_response.json()["document_id"]

        response = test_client.get(
            f"/api/v1/documents/{doc_id}",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert data["document_id"] == doc_id
        assert data["document_name"] == "Get Test"

    def test_save_document_version(self, test_client: TestClient, auth_headers):
        """Test saving a new document version."""
        create_response = test_client.post(
            "/api/v1/documents",
            headers=auth_headers,
            json={"document_name": "Version Test"}
        )
        doc_id = create_response.json()["document_id"]

        response = test_client.put(
            f"/api/v1/documents/{doc_id}/versions",
            headers=auth_headers,
            json={"content_json": {"sections": []}}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["version"] == "2.0"

    def test_get_document_versions(self, test_client: TestClient, auth_headers):
        """Test getting document version history."""
        create_response = test_client.post(
            "/api/v1/documents",
            headers=auth_headers,
            json={"document_name": "History Test"}
        )
        doc_id = create_response.json()["document_id"]

        test_client.put(
            f"/api/v1/documents/{doc_id}/versions",
            headers=auth_headers,
            json={"content_json": {"sections": []}}
        )

        response = test_client.get(
            f"/api/v1/documents/{doc_id}/versions",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert "versions" in data
        assert len(data["versions"]) >= 2


class TestOntologyEndpoints:
    """Integration tests for ontology endpoints."""

    def test_get_ontology_status(self, test_client: TestClient, auth_headers):
        """Test getting PCA RDL ontology status (GraphDB unreachable in tests → 'unavailable', not an error)."""
        response = test_client.get(
            "/api/v1/ontology/status",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert "status" in data

    def test_ontology_requires_auth(self, test_client: TestClient):
        """Test that ontology endpoints require authentication."""
        response = test_client.get(
            "/api/v1/ontology/status"
        )

        assert response.status_code == 401


class TestMappingEndpoints:
    """Integration tests for mapping endpoints."""

    def test_mappings_requires_auth(self, test_client: TestClient):
        """Test that mapping endpoints require authentication."""
        response = test_client.get(
            "/api/v1/mappings/some-document-id"
        )

        assert response.status_code == 401

    def test_validate_inline_mappings(self, test_client: TestClient, auth_headers):
        """Test inline mapping validation."""
        response = test_client.post(
            "/api/v1/mappings/some-document-id/validate-inline",
            headers=auth_headers,
            json=[
                {
                    "row_id": "row-1",
                    "type": "Quality",
                    "company_mapping_quality_name": "Test Property",
                    "company_mapping_quality_data_type": "xsd:string"
                }
            ]
        )

        assert response.status_code == 200
        data = response.json()
        assert "results" in data


class TestHealthEndpoint:
    """Test health check endpoint."""

    def test_health_check(self, test_client: TestClient):
        """Test health check endpoint."""
        response = test_client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"


# ── §2.4 U. Additional Integration Tests ────────────────────────────────
# Note: two plan items duplicate existing coverage above and are intentionally
# not re-added (test_get_ontology_status, test_get_document_versions_list).
# "test_validate_owl_consistency" / "test_validate_shacl" and "test_signup_rate_limit"
# name endpoints/behavior that don't exist in the current API — they're replaced below
# with tests of the real equivalent routes/behavior (see each class docstring).


class TestAuthEndpointsExtended:
    """Additional auth endpoint coverage."""

    def test_signup_success(self, test_client: TestClient, test_company):
        response = test_client.post(
            "/api/v1/auth/signup",
            json={
                "email": "newsignup@example.com",
                "password": "secret123",
                "full_name": "New Signup",
                "company_id": test_company.company_id,
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["user"]["email"] == "newsignup@example.com"
        assert "access_token" in data

    def test_signup_duplicate_email(self, test_client: TestClient, test_company, test_user):
        response = test_client.post(
            "/api/v1/auth/signup",
            json={
                "email": test_user.email,
                "password": "secret123",
                "full_name": "Dup",
                "company_id": test_company.company_id,
            },
        )

        assert response.status_code == 400

    def test_login_rate_limited(self, test_client: TestClient, test_db: Session, test_user):
        """AuthService rate-limits by IP after 5 failed USER_LOGIN attempts within 15
        minutes. The login route surfaces this as 429 Too Many Requests, distinct from
        the generic 401 used for bad credentials — there is no signup-side rate limit."""
        from app.services.audit_service import log_audit

        for _ in range(5):
            log_audit(
                test_db, user_id=test_user.user_id, action_type="USER_LOGIN",
                entity_type="session", log_type="error",
                details={"error": "bad"}, ip_address="testclient",
            )

        response = test_client.post(
            "/api/v1/auth/login",
            json={"email": test_user.email, "password": "test_password_123"},
        )

        assert response.status_code == 429
        assert "Too many" in response.json()["detail"]

    def test_logout_success(self, test_client: TestClient, auth_headers):
        response = test_client.post("/api/v1/auth/logout", headers=auth_headers)

        assert response.status_code == 200
        assert response.json()["message"] == "Successfully logged out"

    def test_get_me(self, test_client: TestClient, auth_headers, test_user):
        response = test_client.get("/api/v1/auth/me", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert data["email"] == test_user.email
        assert data["user_id"] == test_user.user_id

    def test_get_companies_public(self, test_client: TestClient, test_company):
        response = test_client.get("/api/v1/auth/companies")

        assert response.status_code == 200
        data = response.json()
        assert any(c["company_id"] == test_company.company_id for c in data)


class TestDocumentEndpointsExtended:
    """Additional document endpoint coverage."""

    def test_get_document_latest_version(self, test_client: TestClient, auth_headers):
        create_response = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Latest Test"},
        )
        doc_id = create_response.json()["document_id"]

        response = test_client.get(f"/api/v1/documents/{doc_id}/versions/latest", headers=auth_headers)

        assert response.status_code == 200
        assert response.json()["version"] == "1.0"

    def test_get_document_specific_version(self, test_client: TestClient, auth_headers):
        create_response = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Specific Version Test"},
        )
        doc_id = create_response.json()["document_id"]

        response = test_client.get(f"/api/v1/documents/{doc_id}/versions/1.0", headers=auth_headers)

        assert response.status_code == 200
        assert response.json()["version"] == "1.0"

    def test_export_document(self, test_client: TestClient, auth_headers):
        create_response = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Export Test"},
        )
        doc_id = create_response.json()["document_id"]

        response = test_client.get(f"/api/v1/documents/{doc_id}/export", headers=auth_headers)

        assert response.status_code == 200
        assert response.json()["Title"] == "Export Test"

    def test_delete_document(self, test_client: TestClient, auth_headers):
        create_response = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Delete Test"},
        )
        doc_id = create_response.json()["document_id"]

        response = test_client.delete(f"/api/v1/documents/{doc_id}", headers=auth_headers)

        assert response.status_code == 200
        assert response.json()["message"] == "Document archived successfully"

        get_response = test_client.get(f"/api/v1/documents/{doc_id}", headers=auth_headers)
        assert get_response.status_code == 404

    def test_create_document_duplicate_name(self, test_client: TestClient, auth_headers):
        test_client.post("/api/v1/documents", headers=auth_headers, json={"document_name": "Dup Doc"})

        response = test_client.post("/api/v1/documents", headers=auth_headers, json={"document_name": "Dup Doc"})

        assert response.status_code == 409


class TestOntologyEndpointsExtended:
    """Additional ontology endpoint coverage — mocks graphdb_client so the real
    OntologyService + route wiring runs down to the GraphDB boundary."""

    def test_get_pca_rdl_version(self, test_client: TestClient, auth_headers):
        with patch.object(graphdb_client, "get_pca_rdl_core_version", new=AsyncMock(return_value="2.3.0")):
            response = test_client.get("/api/v1/ontology/pca-rdl/version", headers=auth_headers)

        assert response.status_code == 200
        assert response.json()["pca_rdl_version"] == "2.3.0"

    def test_get_pca_classes(self, test_client: TestClient, auth_headers):
        classes = [{"classUri": "http://x/C1", "classLabel": "C1"}]
        with patch.object(graphdb_client, "get_pca_rdl_classes", new=AsyncMock(return_value=classes)):
            response = test_client.get("/api/v1/ontology/pca-rdl/classes", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1
        assert data["pca_classes"] == classes

    def test_get_all_qualities(self, test_client: TestClient, auth_headers):
        qualities = [{"uri": "http://x/q1", "label": "Q1"}]
        with patch.object(graphdb_client, "get_all_pca_qualities", new=AsyncMock(return_value=qualities)):
            response = test_client.get("/api/v1/ontology/pca-rdl/all-qualities", headers=auth_headers)

        assert response.status_code == 200
        assert response.json()["count"] == 1

    def test_get_all_activities(self, test_client: TestClient, auth_headers):
        activities = [{"uri": "http://x/a1", "label": "A1"}]
        with patch.object(graphdb_client, "get_all_pca_activities", new=AsyncMock(return_value=activities)):
            response = test_client.get("/api/v1/ontology/pca-rdl/all-activities", headers=auth_headers)

        assert response.status_code == 200
        assert response.json()["count"] == 1

    def test_get_named_graphs(self, test_client: TestClient, auth_headers):
        graphs = [{"graph_uri": "http://x/g1", "type": "custom"}]
        with patch.object(graphdb_client, "get_named_graphs", new=AsyncMock(return_value=graphs)):
            response = test_client.get("/api/v1/ontology/named-graphs", headers=auth_headers)

        assert response.status_code == 200
        assert response.json()["count"] == 1

    def test_get_mapped_classes(self, test_client: TestClient, auth_headers):
        with patch.object(graphdb_client, "get_all_mapped_classes", new=AsyncMock(return_value=["http://x/C1"])):
            response = test_client.get("/api/v1/ontology/mapped-classes", headers=auth_headers)

        assert response.status_code == 200
        assert response.json()["mapped_classes"] == ["http://x/C1"]

    def test_get_mapped_classes_with_labels(self, test_client: TestClient, auth_headers):
        classes = [{"classUri": "http://x/C1", "classLabel": "C1"}]
        with patch.object(graphdb_client, "get_all_mapped_classes_with_labels", new=AsyncMock(return_value=classes)):
            response = test_client.get("/api/v1/ontology/mapped-classes-with-labels", headers=auth_headers)

        assert response.status_code == 200
        assert response.json()["mapped_classes"] == classes

    def test_list_ontology_files(self, test_client: TestClient, test_db: Session):
        company = _make_company(test_db)
        admin = _make_user(test_db, company, role="admin")

        response = test_client.get("/api/v1/ontology/files", headers=_headers_for(admin))

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert data["files"] == []


class TestValidationEndpoints:
    """Validation pipeline endpoints. Real routes are /shacl/completeness,
    /owl/iri-validation, /shacl/uri-verification, /owl/domain-range"""

    def test_validate_all(self, test_client: TestClient, auth_headers):
        response = test_client.post(
            "/api/v1/validation/validate", headers=auth_headers, json={"sections": []},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["overall_status"] == "pass"
        assert data["owl"]["status"] == "pass"

    def test_validate_owl_domain_range(self, test_client: TestClient, auth_headers):
        section = {
            "id": "s1",
            "pcaClass": {"pcaUri": "http://x/ClassA", "pcaName": "ClassA"},
            "qualities": [{"id": "q1", "pcaName": "Pressure", "pcaUri": "http://x/Pressure"}],
            "activities": [],
        }
        applicability = {"valid_qualities": set(), "valid_activities": set()}
        with patch.object(
            graphdb_client, "check_class_property_applicability",
            new=AsyncMock(return_value=applicability),
        ):
            response = test_client.post(
                "/api/v1/validation/owl/domain-range", headers=auth_headers,
                json={"sections": [section]},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["available"] is True
        assert len(data["violations"]) == 1
        assert data["violations"][0]["severity"] == "warning"

    def test_validate_owl_domain_range_unavailable(self, test_client: TestClient, auth_headers):
        """GraphDB raising leaves available=False — the layer degrades gracefully
        instead of surfacing a 500."""
        section = {
            "id": "s1",
            "pcaClass": {"pcaUri": "http://x/ClassA", "pcaName": "ClassA"},
            "qualities": [{"id": "q1", "pcaName": "Pressure", "pcaUri": "http://x/Pressure"}],
            "activities": [],
        }
        with patch.object(
            graphdb_client, "check_class_property_applicability",
            new=AsyncMock(side_effect=ConnectionError("GraphDB unreachable")),
        ):
            response = test_client.post(
                "/api/v1/validation/owl/domain-range", headers=auth_headers,
                json={"sections": [section]},
            )

        assert response.status_code == 200
        assert response.json()["available"] is False

    def test_validate_shacl_uri_verification(self, test_client: TestClient, auth_headers):
        """With a well-formed pcaUri present, the service actually calls GraphDB via
        OntologyService.verify_uris — mocked at the graphdb_client boundary so the real
        ShaclValidationService violation-building logic runs end to end."""
        section = {
            "id": "s1", "pcaClass": None,
            "qualities": [{"id": "q1", "pcaName": "Pressure", "pcaUri": "http://x/Pressure"}],
            "activities": [],
        }
        with patch.object(
            graphdb_client, "verify_uri_exists",
            new=AsyncMock(return_value={"http://x/Pressure": False}),
        ):
            response = test_client.post(
                "/api/v1/validation/shacl/uri-verification", headers=auth_headers,
                json={"sections": [section]},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["available"] is True
        assert len(data["violations"]) == 1
        assert data["violations"][0]["uri"] == "http://x/Pressure"

    def test_validate_owl_iri_format(self, test_client: TestClient, auth_headers):
        section = {
            "id": "s1", "pcaClass": None,
            "qualities": [{"id": "q1", "pcaName": "Pressure", "internalUri": "not a uri"}],
            "activities": [],
        }
        response = test_client.post(
            "/api/v1/validation/owl/iri-validation", headers=auth_headers,
            json={"sections": [section]},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "error"
        assert len(data["violations"]) == 1

    def test_validate_shacl_completeness(self, test_client: TestClient, auth_headers):
        section = {
            "id": "s1", "pcaClass": None,
            "qualities": [{"id": "q1", "pcaName": "Pressure"}],
            "activities": [],
        }
        response = test_client.post(
            "/api/v1/validation/shacl/completeness", headers=auth_headers,
            json={"sections": [section]},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "warning"
        assert len(data["violations"]) == 1


class TestComparisonEndpoints:
    """Comparison endpoints."""

    def test_comparison_overview(self, test_client: TestClient, auth_headers, test_company):
        response = test_client.get(
            "/api/v1/comparison/", headers=auth_headers,
            params={"company_ids": [test_company.company_id]},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["companies"][0]["company_id"] == test_company.company_id
        assert data["comparison"] == []

    def test_comparison_my_classes(self, test_client: TestClient, auth_headers):
        response = test_client.get("/api/v1/comparison/my-classes", headers=auth_headers)

        assert response.status_code == 200
        assert response.json() == []

    def test_comparison_export(self, test_client: TestClient, auth_headers, test_company):
        response = test_client.get(
            "/api/v1/comparison/export", headers=auth_headers,
            params={"company_ids": [test_company.company_id]},
        )

        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/csv")


class TestCompanyEndpoints:
    """Company management endpoints — admin only."""

    def test_create_company(self, test_client: TestClient, test_db: Session):
        company = _make_company(test_db)
        admin = _make_user(test_db, company, role="admin")

        response = test_client.post(
            "/api/v1/companies/", headers=_headers_for(admin),
            json={"company_name": "Brand New Co"},
        )

        assert response.status_code == 201
        assert response.json()["company_name"] == "Brand New Co"

    def test_get_companies(self, test_client: TestClient, test_db: Session, test_company):
        company = _make_company(test_db)
        admin = _make_user(test_db, company, role="admin")

        response = test_client.get("/api/v1/companies/", headers=_headers_for(admin))

        assert response.status_code == 200
        data = response.json()
        assert any(c["company_id"] == test_company.company_id for c in data)

    def test_update_company(self, test_client: TestClient, test_db: Session, test_company):
        company = _make_company(test_db)
        admin = _make_user(test_db, company, role="admin")

        response = test_client.put(
            f"/api/v1/companies/{test_company.company_id}", headers=_headers_for(admin),
            json={"company_name": "Renamed Co"},
        )

        assert response.status_code == 200
        assert response.json()["company_name"] == "Renamed Co"

    def test_delete_company(self, test_client: TestClient, test_db: Session, test_company):
        company = _make_company(test_db)
        admin = _make_user(test_db, company, role="admin")

        response = test_client.delete(f"/api/v1/companies/{test_company.company_id}", headers=_headers_for(admin))

        assert response.status_code == 204


class TestSectionEndpointsExtended:
    """Section endpoints."""

    def test_get_sections(self, test_client: TestClient, auth_headers):
        create_response = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Section Test"},
        )
        doc_id = create_response.json()["document_id"]

        response = test_client.get(f"/api/v1/sections/{doc_id}", headers=auth_headers)

        assert response.status_code == 200
        assert response.json() == []

    def test_update_section(self, test_client: TestClient, auth_headers):
        create_response = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Section Update Test"},
        )
        doc_id = create_response.json()["document_id"]

        response = test_client.put(
            f"/api/v1/sections/{doc_id}/new-section",
            headers=auth_headers,
            json={"pcaClass": {"classUri": "http://x/C1"}},
        )

        assert response.status_code == 200
        assert response.json()["message"] == "Section updated"

        sections = test_client.get(f"/api/v1/sections/{doc_id}", headers=auth_headers).json()
        assert len(sections) == 1
        assert sections[0]["id"] == "new-section"


class TestAuditEndpointsExtended:
    """Audit log endpoints."""

    def test_get_audit_logs(self, test_client: TestClient, auth_headers):
        test_client.post("/api/v1/auth/logout", headers=auth_headers)

        response = test_client.get("/api/v1/audit/", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        assert any(log["actionType"] == "USER_LOGOUT" for log in data["logs"])

    def test_get_audit_actions(self, test_client: TestClient, auth_headers):
        response = test_client.get("/api/v1/audit/actions", headers=auth_headers)

        assert response.status_code == 200
        assert "USER_LOGIN" in response.json()["actions"]

    def test_get_audit_types(self, test_client: TestClient, auth_headers):
        response = test_client.get("/api/v1/audit/types", headers=auth_headers)

        assert response.status_code == 200
        assert response.json()["types"] == ["success", "error", "info"]


class TestUserEndpoints:
    """User management endpoints — System company admins only."""

    def test_get_users(self, test_client: TestClient, test_db: Session, test_user):
        system_company = _make_company(test_db, "System")
        sys_admin = _make_user(test_db, system_company, role="admin")

        response = test_client.get("/api/v1/users/", headers=_headers_for(sys_admin))

        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1

    def test_update_user_role(self, test_client: TestClient, test_db: Session, test_user):
        system_company = _make_company(test_db, "System")
        sys_admin = _make_user(test_db, system_company, role="admin")

        response = test_client.patch(
            f"/api/v1/users/{test_user.user_id}/role",
            headers=_headers_for(sys_admin),
            json={"role": "admin"},
        )

        assert response.status_code == 200
        assert response.json()["role"] == "admin"


class TestExportEndpointsExtended:
    """Export endpoints."""

    def test_export_semantic_contract(self, test_client: TestClient, auth_headers):
        create_response = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Contract Test"},
        )
        doc_id = create_response.json()["document_id"]
        versions_response = test_client.get(f"/api/v1/documents/{doc_id}/versions", headers=auth_headers)
        history_id = versions_response.json()["versions"][0]["document_history_id"]

        response = test_client.get(f"/api/v1/export/semantic-contract/{history_id}", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert data["semantic_contract_version"] == "1.0"
        assert data["data"]["Title"] == "Contract Test"


class TestReviewEndpointsExtended:
    """Review queue endpoint."""

    def test_get_review_queue(self, test_client: TestClient, auth_headers):
        response = test_client.get("/api/v1/reviews/queue", headers=auth_headers)

        assert response.status_code == 200
        assert response.json() == []
