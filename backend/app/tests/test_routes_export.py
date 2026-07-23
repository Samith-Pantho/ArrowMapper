"""Coverage-focused tests for app/api/routes/export.py — branches (not-found,
service errors) not already exercised by app/tests/integration/test_api.py.
"""
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.services.export_service import ExportService


class TestExportRoutes:
    def test_export_semantic_contract_not_found(self, test_client: TestClient, auth_headers):
        response = test_client.get("/api/v1/export/semantic-contract/9.9-missing", headers=auth_headers)

        assert response.status_code == 404
        assert response.json()["detail"] == "Document version not found"

    def test_export_semantic_contract_not_found_after_ownership_check(self, test_client: TestClient, auth_headers):
        """Ownership check passes (version exists and is owned by the caller), but the
        service layer reports no contract — covers the route's own not-found branch."""
        create_resp = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Export Contract Post-Ownership None"},
        )
        doc_id = create_resp.json()["document_id"]
        versions = test_client.get(f"/api/v1/documents/{doc_id}/versions", headers=auth_headers).json()["versions"]
        version_id = versions[0]["document_history_id"]

        with patch.object(ExportService, "export_semantic_contract", return_value=None):
            response = test_client.get(f"/api/v1/export/semantic-contract/{version_id}", headers=auth_headers)

        assert response.status_code == 404
        assert response.json()["detail"] == "Document version not found"

    def test_export_semantic_contract_internal_error(self, test_client: TestClient, auth_headers):
        create_resp = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Export Contract Err"},
        )
        doc_id = create_resp.json()["document_id"]
        versions = test_client.get(f"/api/v1/documents/{doc_id}/versions", headers=auth_headers).json()["versions"]
        version_id = versions[0]["document_history_id"]

        with patch.object(ExportService, "export_semantic_contract", side_effect=Exception("boom")):
            response = test_client.get(f"/api/v1/export/semantic-contract/{version_id}", headers=auth_headers)

        assert response.status_code == 500
