from unittest.mock import patch

from fastapi.testclient import TestClient

from app.services.section_service import SectionService


class TestSectionRoutes:

    def test_list_sections_not_found(self, test_client: TestClient, auth_headers):
        response = test_client.get("/api/v1/sections/does-not-exist", headers=auth_headers)

        assert response.status_code == 404
        assert response.json()["detail"] == "Document not found"

    def test_list_sections_error(self, test_client: TestClient, auth_headers):
        create_resp = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "List Sections Err"},
        )
        doc_id = create_resp.json()["document_id"]

        with patch.object(SectionService, "get_sections", side_effect=RuntimeError("db down")):
            response = test_client.get(f"/api/v1/sections/{doc_id}", headers=auth_headers)

        assert response.status_code == 500
        assert "db down" in response.json()["detail"]

    def test_update_section_document_not_found(self, test_client: TestClient, auth_headers):
        """SectionService.update_section returns False (e.g. no DocumentHistory for this
        document), so the route surfaces a 400. The document must exist and be owned by the
        caller to pass the ownership check ahead of the service call."""
        create_resp = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Update Section Not Found"},
        )
        doc_id = create_resp.json()["document_id"]

        with patch.object(SectionService, "update_section", return_value=False):
            response = test_client.put(
                f"/api/v1/sections/{doc_id}/section-1",
                headers=auth_headers,
                json={"pcaClass": {"classUri": "http://x/C1"}},
            )

        assert response.status_code == 400
        assert response.json()["detail"] == "Failed to update section"

    def test_update_section_error(self, test_client: TestClient, auth_headers):
        create_resp = test_client.post(
            "/api/v1/documents", headers=auth_headers, json={"document_name": "Update Section Err"},
        )
        doc_id = create_resp.json()["document_id"]

        with patch.object(SectionService, "update_section", side_effect=RuntimeError("db down")):
            response = test_client.put(
                f"/api/v1/sections/{doc_id}/section-1",
                headers=auth_headers,
                json={"pcaClass": {"classUri": "http://x/C1"}},
            )

        assert response.status_code == 500
        assert "db down" in response.json()["detail"]
