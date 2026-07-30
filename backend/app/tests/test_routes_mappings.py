"""Coverage-focused tests for app/api/routes/mappings.py — branches (validation
errors, service errors) not already exercised by app/tests/integration/test_api.py.
"""
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.services.validation_service import ValidationService


class TestMappingsRoutes:

    def test_validate_inline_mappings_unexpected_exception(self, test_client: TestClient, auth_headers):
        with patch.object(ValidationService, "validate_inline_mappings", side_effect=RuntimeError("boom")):
            response = test_client.post(
                "/api/v1/mappings/some-doc/validate-inline",
                headers=auth_headers,
                json=[],
            )

        assert response.status_code == 500
        assert response.json()["detail"] == "Internal server error"

    def test_validate_inline_mappings_httpexception_passthrough(self, test_client: TestClient, auth_headers):
        from fastapi import HTTPException

        with patch.object(
            ValidationService, "validate_inline_mappings",
            side_effect=HTTPException(status_code=418, detail="teapot"),
        ):
            response = test_client.post(
                "/api/v1/mappings/some-doc/validate-inline",
                headers=auth_headers,
                json=[],
            )

        assert response.status_code == 418
        assert response.json()["detail"] == "teapot"
