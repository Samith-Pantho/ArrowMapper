"""Coverage-focused tests for app/api/routes/documents.py — branches
(permission-denied, not-found, service errors) not already exercised by
app/tests/integration/test_api.py.
"""
import uuid
from unittest.mock import patch, AsyncMock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.models import AuditLog, Company, DocumentHistory, PCArdlOntology, User
from app.shared.auth_utils import hash_password, create_access_token
from app.services.document_service import DocumentService
from app.services.ontology_service import OntologyService
from app.services.validation_service import ValidationService


def _validation_result(overall_status: str) -> dict:
    warning_count = 1 if overall_status == "warning" else 0
    error_count = 1 if overall_status == "error" else 0
    unavailable = overall_status == "incomplete"
    return {
        "completeness": {"status": "warning" if warning_count else "pass", "violations": []},
        "iri_syntax": {"status": "error" if error_count else "pass", "violations": []},
        "term_existence": {
            "status": "unavailable" if unavailable else "pass",
            "violations": [],
            "available": not unavailable,
        },
        "applicability": {
            "status": "unavailable" if unavailable else "pass",
            "violations": [],
            "available": not unavailable,
        },
        "sections": [{"section_id": "s1", "errorCount": error_count, "warningCount": warning_count}],
        "overall_status": overall_status,
    }


@pytest.fixture(autouse=True)
def cached_ontology_version():
    """Route tests do not need a live GraphDB version lookup."""
    with patch.object(
        OntologyService,
        "get_cached_pca_rdl_version",
        new=AsyncMock(return_value="validation-test-ontology"),
    ):
        yield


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


class TestDocumentRoutes:
    def test_save_gate_pass_creates_one_version(self, test_client, test_db, auth_headers):
        created = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Gate Pass"}
        ).json()
        before = test_db.query(DocumentHistory).filter(
            DocumentHistory.document_id == created["document_id"]
        ).count()

        validator = AsyncMock(return_value=_validation_result("pass"))
        with patch.object(ValidationService, "validate_sections", new=validator):
            response = test_client.put(
                f"/api/v1/documents/{created['document_id']}/versions",
                headers=auth_headers,
                json={"content_json": {"sections": []}},
            )

        assert response.status_code == 200
        assert response.json()["validation_status"] == "pass"
        assert validator.await_count == 1
        after = test_db.query(DocumentHistory).filter(
            DocumentHistory.document_id == created["document_id"]
        ).count()
        assert after == before + 1

    def test_save_from_a_version_that_is_no_longer_the_latest_is_refused(self, test_client, test_db, auth_headers):
        created = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Stale Save"}
        ).json()
        url = f"/api/v1/documents/{created['document_id']}/versions"
        validator = AsyncMock(return_value=_validation_result("pass"))
        with patch.object(ValidationService, "validate_sections", new=validator):
            first = test_client.put(url, headers=auth_headers, json={"content_json": {"sections": [], "Version": "1.0"}})
            again = test_client.put(url, headers=auth_headers, json={"content_json": {"sections": [], "Version": "1.0"}})
            current = test_client.put(
                url, headers=auth_headers, json={"content_json": {"sections": [], "Version": first.json()["version"]}}
            )

        assert first.status_code == 200 and first.json()["version"] == "2.0"
        assert again.status_code == 500
        assert again.json()["detail"]["message"] == "Only the latest version of a document can be edited."
        assert (again.json()["detail"]["submitted_version"], again.json()["detail"]["latest_version"]) == ("1.0", "2.0")
        assert current.status_code == 200 and current.json()["version"] == "3.0"
        versions = test_db.query(DocumentHistory).filter(DocumentHistory.document_id == created["document_id"]).count()
        assert versions == 3                          # 1.0 from creation, then 2.0 and 3.0; the refused save wrote none

    def test_save_gate_warning_creates_version_and_preserves_status(
        self, test_client, test_db, auth_headers
    ):
        created = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Gate Warning"}
        ).json()
        with patch.object(
            ValidationService, "validate_sections", new=AsyncMock(return_value=_validation_result("warning"))
        ):
            response = test_client.put(
                f"/api/v1/documents/{created['document_id']}/versions",
                headers=auth_headers,
                json={"content_json": {"sections": []}},
            )

        assert response.status_code == 200
        history = test_db.query(DocumentHistory).filter(
            DocumentHistory.document_history_id == response.json()["document_history_id"]
        ).one()
        assert history.validation_status == "warning"
        assert DocumentService._stored_validation_summary(history)["warning_count"] == 1

    def test_save_gate_error_rejects_without_version_and_audits(
        self, test_client, test_db, auth_headers
    ):
        created = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Gate Error"}
        ).json()
        before = test_db.query(DocumentHistory).filter(
            DocumentHistory.document_id == created["document_id"]
        ).count()
        rows_before = test_db.query(PCArdlOntology).count()
        with patch.object(
            ValidationService, "validate_sections", new=AsyncMock(return_value=_validation_result("error"))
        ):
            response = test_client.put(
                f"/api/v1/documents/{created['document_id']}/versions",
                headers=auth_headers,
                json={"content_json": {"sections": [{
                    "id": "s1",
                    "pcaClass": {"classUri": "http://example.com/Class", "classLabel": "Class"},
                    "qualities": [],
                    "activities": [],
                }]}},
            )

        assert response.status_code == 422
        assert response.json()["detail"]["validation"]["overall_status"] == "error"
        assert test_db.query(DocumentHistory).filter(
            DocumentHistory.document_id == created["document_id"]
        ).count() == before
        assert test_db.query(PCArdlOntology).count() == rows_before
        rejection = test_db.query(AuditLog).filter(
            AuditLog.entity_id == created["document_id"],
            AuditLog.action_type == "DOCUMENT_SAVE_REJECTED",
        ).one()
        assert rejection.log_type == "error"
        assert "validation status error" in rejection.details
        assert test_db.query(AuditLog).filter(
            AuditLog.entity_id == created["document_id"],
            AuditLog.action_type == "DOCUMENT_UPDATE",
            AuditLog.log_type == "success",
        ).count() == 0

    def test_save_gate_incomplete_returns_503_without_version(
        self, test_client, test_db, auth_headers
    ):
        created = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Gate Unavailable"}
        ).json()
        before = test_db.query(DocumentHistory).filter(
            DocumentHistory.document_id == created["document_id"]
        ).count()
        with patch.object(
            ValidationService, "validate_sections", new=AsyncMock(return_value=_validation_result("incomplete"))
        ):
            response = test_client.put(
                f"/api/v1/documents/{created['document_id']}/versions",
                headers=auth_headers,
                json={"content_json": {"sections": []}},
            )

        assert response.status_code == 503
        assert test_db.query(DocumentHistory).filter(
            DocumentHistory.document_id == created["document_id"]
        ).count() == before

    def test_save_gate_ignores_client_validation_claim_and_revalidates(
        self, test_client, test_db, auth_headers
    ):
        created = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Gate Revalidate"}
        ).json()
        validator = AsyncMock(return_value=_validation_result("error"))
        with patch.object(ValidationService, "validate_sections", new=validator):
            response = test_client.put(
                f"/api/v1/documents/{created['document_id']}/versions",
                headers=auth_headers,
                json={
                    "content_json": {"sections": []},
                    "validation_result": {"overall_status": "pass"},
                },
            )

        assert response.status_code == 422
        assert validator.await_count == 1

    def test_save_gate_rolls_back_failure_after_validation(
        self, test_client, test_db, auth_headers
    ):
        created = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Gate Rollback"}
        ).json()
        history_before = test_db.query(DocumentHistory).filter(
            DocumentHistory.document_id == created["document_id"]
        ).count()
        rows_before = test_db.query(PCArdlOntology).count()
        with patch.object(
            ValidationService, "validate_sections", new=AsyncMock(return_value=_validation_result("pass"))
        ), patch.object(
            DocumentService, "_insert_versioned_ontology_data", side_effect=RuntimeError("forced failure")
        ):
            response = test_client.put(
                f"/api/v1/documents/{created['document_id']}/versions",
                headers=auth_headers,
                json={"content_json": {"sections": []}},
            )

        assert response.status_code == 500
        assert test_db.query(DocumentHistory).filter(
            DocumentHistory.document_id == created["document_id"]
        ).count() == history_before
        assert test_db.query(PCArdlOntology).count() == rows_before

    def test_tenant_access_is_checked_before_save_validation(
        self, test_client, test_db, auth_headers
    ):
        other_company = _make_company(test_db, "Gate Other Co")
        other_user = _make_user(test_db, other_company)
        created = test_client.post(
            "/api/v1/documents",
            headers=_headers_for(other_user),
            json={"document_name": "Gate Other Document"},
        ).json()
        validator = AsyncMock(return_value=_validation_result("pass"))
        with patch.object(ValidationService, "validate_sections", new=validator):
            response = test_client.put(
                f"/api/v1/documents/{created['document_id']}/versions",
                headers=auth_headers,
                json={"content_json": {"sections": []}},
            )

        assert response.status_code == 404
        assert validator.await_count == 0

    def test_create_document_internal_error(self, test_client: TestClient, auth_headers):
        with patch.object(DocumentService, "create_document", side_effect=Exception("boom")):
            response = test_client.post(
                "/api/v1/documents", headers=auth_headers,
                json={"document_name": "Err Doc"},
            )

        assert response.status_code == 500
        assert response.json()["detail"] == "Internal server error"

    def test_list_documents_rejects_admin(self, test_client: TestClient, test_db: Session, auth_headers, test_company):
        """The document routes are gated by get_standard_user, so an admin cannot
        list another company's documents — nor reach the endpoint at all."""
        create_resp = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Filtered Doc"},
        )
        assert create_resp.status_code == 200

        admin_company = _make_company(test_db, "Admin Home Co")
        admin = _make_user(test_db, admin_company, role="admin")

        response = test_client.get(
            "/api/v1/documents",
            headers=_headers_for(admin),
            params={"company_id": test_company.company_id},
        )

        assert response.status_code == 403
        assert response.json()["detail"] == "This endpoint is not available to administrators"

    def test_list_documents_propagates_http_exception(self, test_client: TestClient, auth_headers):
        with patch.object(DocumentService, "get_documents", side_effect=HTTPException(status_code=418, detail="teapot")):
            response = test_client.get("/api/v1/documents", headers=auth_headers)

        assert response.status_code == 418

    def test_list_documents_internal_error(self, test_client: TestClient, auth_headers):
        with patch.object(DocumentService, "get_documents", side_effect=Exception("boom")):
            response = test_client.get("/api/v1/documents", headers=auth_headers)

        assert response.status_code == 500
        assert response.json()["detail"] == "Internal server error"

    def test_get_document_internal_error(self, test_client: TestClient, auth_headers):
        create_resp = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Get Doc Err"},
        )
        doc_id = create_resp.json()["document_id"]

        with patch.object(DocumentService, "get_document", side_effect=Exception("boom")):
            response = test_client.get(f"/api/v1/documents/{doc_id}", headers=auth_headers)

        assert response.status_code == 500
        assert response.json()["detail"] == "Internal server error"

    def test_get_document_not_found_after_ownership_check(self, test_client: TestClient, auth_headers):
        """Ownership check passes (document exists and is owned by the caller), but the
        service layer itself reports no document — covers the route's own not-found branch."""
        create_resp = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Get Doc Post-Ownership None"},
        )
        doc_id = create_resp.json()["document_id"]

        with patch.object(DocumentService, "get_document", return_value=None):
            response = test_client.get(f"/api/v1/documents/{doc_id}", headers=auth_headers)

        assert response.status_code == 404
        assert response.json()["detail"] == "Document not found"

    def test_save_document_version_propagates_http_exception(self, test_client: TestClient, auth_headers):
        create_resp = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Teapot Doc"},
        )
        doc_id = create_resp.json()["document_id"]

        with patch.object(DocumentService, "save_document_version", side_effect=HTTPException(status_code=418, detail="teapot")):
            response = test_client.put(
                f"/api/v1/documents/{doc_id}/versions", headers=auth_headers,
                json={"content_json": {"sections": []}},
            )

        assert response.status_code == 418

    def test_save_document_version_not_found(self, test_client: TestClient, auth_headers):
        response = test_client.put(
            "/api/v1/documents/does-not-exist/versions", headers=auth_headers,
            json={"content_json": {"sections": []}},
        )

        assert response.status_code == 404
        assert response.json()["detail"] == "Document not found"

    def test_save_document_version_permission_denied(self, test_client: TestClient, test_db: Session, auth_headers):
        """A document owned by a different company is gated by require_document_access
        before the service layer ever runs — same 404 as the read endpoints, not a 400."""
        other_company = _make_company(test_db, "Other Save Co")
        other_user = _make_user(test_db, other_company, role="user")
        create_resp = test_client.post(
            "/api/v1/documents", headers=_headers_for(other_user), json={"document_name": "Not Mine"},
        )
        doc_id = create_resp.json()["document_id"]

        response = test_client.put(
            f"/api/v1/documents/{doc_id}/versions", headers=auth_headers,
            json={"content_json": {"sections": []}},
        )

        assert response.status_code == 404
        assert response.json()["detail"] == "Document not found"

    def test_save_document_version_internal_error(self, test_client: TestClient, auth_headers):
        create_resp = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Save Err Doc"},
        )
        doc_id = create_resp.json()["document_id"]

        with patch.object(DocumentService, "save_document_version", side_effect=Exception("boom")):
            response = test_client.put(
                f"/api/v1/documents/{doc_id}/versions", headers=auth_headers,
                json={"content_json": {"sections": []}},
            )

        assert response.status_code == 500
        assert response.json()["detail"] == "Internal server error"

    def test_save_document_version_value_error_returns_400(self, test_client: TestClient, auth_headers):
        """DocumentService raising ValueError/PermissionError internally maps to
        400 — distinct from the 404 the access-control gate raises."""
        create_resp = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Bad Version Doc"},
        )
        doc_id = create_resp.json()["document_id"]

        with patch.object(DocumentService, "save_document_version", side_effect=ValueError("bad version")):
            response = test_client.put(
                f"/api/v1/documents/{doc_id}/versions", headers=auth_headers,
                json={"content_json": {"sections": []}},
            )

        assert response.status_code == 400
        assert response.json()["detail"] == "bad version"

    def test_get_document_versions_not_found(self, test_client: TestClient, auth_headers):
        with patch.object(DocumentService, "get_document_versions", return_value=None):
            response = test_client.get("/api/v1/documents/some-id/versions", headers=auth_headers)

        assert response.status_code == 404
        assert response.json()["detail"] == "Document not found"

    def test_get_document_versions_internal_error(self, test_client: TestClient, auth_headers):
        create_resp = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Get Versions Err"},
        )
        doc_id = create_resp.json()["document_id"]

        with patch.object(DocumentService, "get_document_versions", side_effect=Exception("boom")):
            response = test_client.get(f"/api/v1/documents/{doc_id}/versions", headers=auth_headers)

        assert response.status_code == 500
        assert response.json()["detail"] == "Internal server error"

    def test_get_latest_document_version_not_found(self, test_client: TestClient, auth_headers):
        response = test_client.get("/api/v1/documents/does-not-exist/versions/latest", headers=auth_headers)

        assert response.status_code == 404
        assert response.json()["detail"] == "Document not found"

    def test_get_latest_document_version_internal_error(self, test_client: TestClient, auth_headers):
        create_resp = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Get Latest Err"},
        )
        doc_id = create_resp.json()["document_id"]

        with patch.object(DocumentService, "get_latest_document_version", side_effect=Exception("boom")):
            response = test_client.get(f"/api/v1/documents/{doc_id}/versions/latest", headers=auth_headers)

        assert response.status_code == 500
        assert response.json()["detail"] == "Internal server error"

    def test_get_latest_document_version_not_found_after_ownership_check(self, test_client: TestClient, auth_headers):
        """Ownership check passes, but the service layer reports no latest version — covers
        the route's own not-found branch."""
        create_resp = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Get Latest Post-Ownership None"},
        )
        doc_id = create_resp.json()["document_id"]

        with patch.object(DocumentService, "get_latest_document_version", return_value=None):
            response = test_client.get(f"/api/v1/documents/{doc_id}/versions/latest", headers=auth_headers)

        assert response.status_code == 404
        assert response.json()["detail"] == "Document not found"

    def test_get_specific_document_version_not_found(self, test_client: TestClient, auth_headers):
        create_resp = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Version Not Found"},
        )
        doc_id = create_resp.json()["document_id"]

        response = test_client.get(f"/api/v1/documents/{doc_id}/versions/9.9", headers=auth_headers)

        assert response.status_code == 404
        assert response.json()["detail"] == "Version not found"

    def test_get_specific_document_version_internal_error(self, test_client: TestClient, auth_headers):
        create_resp = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Get Version Err"},
        )
        doc_id = create_resp.json()["document_id"]

        with patch.object(DocumentService, "get_document_version", side_effect=Exception("boom")):
            response = test_client.get(f"/api/v1/documents/{doc_id}/versions/1.0", headers=auth_headers)

        assert response.status_code == 500
        assert response.json()["detail"] == "Internal server error"

    def test_export_document_not_found(self, test_client: TestClient, auth_headers):
        create_resp = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Export Not Found"},
        )
        doc_id = create_resp.json()["document_id"]

        response = test_client.get(
            f"/api/v1/documents/{doc_id}/export", headers=auth_headers, params={"version_id": "9.9"},
        )

        assert response.status_code == 404
        assert response.json()["detail"] == "Document or version not found"

    def test_export_document_internal_error(self, test_client: TestClient, auth_headers):
        create_resp = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Export Err"},
        )
        doc_id = create_resp.json()["document_id"]

        with patch.object(DocumentService, "get_export_json", side_effect=Exception("boom")):
            response = test_client.get(f"/api/v1/documents/{doc_id}/export", headers=auth_headers)

        assert response.status_code == 500
        assert response.json()["detail"] == "Internal server error"

    def test_delete_document_not_found(self, test_client: TestClient, auth_headers):
        response = test_client.delete("/api/v1/documents/does-not-exist", headers=auth_headers)

        assert response.status_code == 404
        assert response.json()["detail"] == "Document not found"

    def test_delete_document_failed(self, test_client: TestClient, auth_headers):
        """require_document_access passes but the service-level archive still fails."""
        create_resp = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Archive Fail Doc"},
        )
        doc_id = create_resp.json()["document_id"]

        with patch.object(DocumentService, "archive_document", return_value=False):
            response = test_client.delete(f"/api/v1/documents/{doc_id}", headers=auth_headers)

        assert response.status_code == 400
        assert response.json()["detail"] == "Failed to archive document"

    def test_delete_document_internal_error(self, test_client: TestClient, auth_headers):
        create_resp = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Delete Err Doc"},
        )
        doc_id = create_resp.json()["document_id"]

        with patch.object(DocumentService, "archive_document", side_effect=Exception("boom")):
            response = test_client.delete(f"/api/v1/documents/{doc_id}", headers=auth_headers)

        assert response.status_code == 500
        assert response.json()["detail"] == "Internal server error"
