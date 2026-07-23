"""Coverage-focused tests for app/api/routes/mappings.py — branches (permission-denied,
not-found, validation errors, service errors) not already exercised by
app/tests/integration/test_api.py.
"""
import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.models import CompanyMappingQuality
from app.services.mapping_service import MappingService
from app.services.validation_service import ValidationService


class TestMappingsRoutes:

    def test_get_mappings_success_empty(self, test_client: TestClient, auth_headers):
        response = test_client.get("/api/v1/mappings/some-doc-version", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert data["quality"] == []
        assert data["potential"] == []

    def test_get_mappings_service_error(self, test_client: TestClient, auth_headers):
        with patch.object(MappingService, "get_quality_mappings", side_effect=RuntimeError("db down")):
            response = test_client.get("/api/v1/mappings/some-doc-version", headers=auth_headers)

        assert response.status_code == 500
        assert response.json()["detail"] == "Internal server error"

    def test_get_mappings_httpexception_passthrough(self, test_client: TestClient, auth_headers):
        """MappingService.get_quality_mappings always catches internally in real usage
        (see mapping_service.py), so the route's `except HTTPException: raise`
        passthrough can only be reached by having the service raise one directly."""
        from fastapi import HTTPException

        with patch.object(
            MappingService, "get_quality_mappings",
            side_effect=HTTPException(status_code=418, detail="teapot"),
        ):
            response = test_client.get("/api/v1/mappings/some-doc-version", headers=auth_headers)

        assert response.status_code == 418
        assert response.json()["detail"] == "teapot"

    def test_save_mappings_success(self, test_client: TestClient, auth_headers):
        # MappingService.save_quality_mappings/save_potential_mappings are mocked to
        # return success here to isolate and cover the route's own success-branch
        # handling in one call (see test_save_mappings_via_real_service_unknown_pca_quality_skipped
        # below for a real, unmocked end-to-end pass through the service).
        with patch.object(
            MappingService, "save_quality_mappings", return_value=(True, "Quality mappings saved successfully")
        ), patch.object(
            MappingService, "save_potential_mappings", return_value=(True, "Potential mappings saved successfully")
        ):
            response = test_client.put(
                "/api/v1/mappings/doc-version-1",
                headers=auth_headers,
                json={
                    "quality_mappings": [
                        {
                            "pca_rdl_quality_id": str(uuid.uuid4()),
                            "company_mapping_quality_name": "Pressure",
                        }
                    ],
                    "potential_mappings": [
                        {
                            "pca_rdl_potential_id": str(uuid.uuid4()),
                            "company_mapping_potential_name": "Start",
                        }
                    ],
                },
            )

        assert response.status_code == 200
        data = response.json()
        assert data["quality_count"] == 1
        assert data["potential_count"] == 1
        assert data["total_count"] == 2

    def test_save_mappings_via_real_service_unknown_pca_quality_skipped(
        self, test_client: TestClient, auth_headers
    ):
        """Exercises the real (unmocked) service path end-to-end. The referenced
        pca_rdl_quality_id doesn't exist, so save_quality_mappings silently skips
        persisting that row (see mapping_service.py's `if not exists: continue`)
        while still reporting success, since the route counts requested rows rather
        than persisted ones."""
        response = test_client.put(
            "/api/v1/mappings/doc-version-1b",
            headers=auth_headers,
            json={
                "quality_mappings": [
                    {
                        "pca_rdl_quality_id": str(uuid.uuid4()),
                        "company_mapping_quality_name": "Pressure",
                    }
                ],
                "potential_mappings": [],
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["quality_count"] == 1
        assert data["potential_count"] == 0

    def test_save_mappings_empty_lists(self, test_client: TestClient, auth_headers):
        response = test_client.put(
            "/api/v1/mappings/doc-version-2",
            headers=auth_headers,
            json={"quality_mappings": [], "potential_mappings": []},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["quality_count"] == 0
        assert data["potential_count"] == 0
        assert data["total_count"] == 0

    def test_save_mappings_both_fail(self, test_client: TestClient, auth_headers):
        """Covers both the quality- and potential-mapping failure branches (each
        appends its own message to `errors`, joined into the 400 detail)."""
        with patch.object(
            MappingService, "save_quality_mappings",
            return_value=(False, "Could not save quality mappings"),
        ), patch.object(
            MappingService, "save_potential_mappings",
            return_value=(False, "Could not save potential mappings"),
        ):
            response = test_client.put(
                "/api/v1/mappings/doc-version-3",
                headers=auth_headers,
                json={
                    "quality_mappings": [
                        {
                            "pca_rdl_quality_id": str(uuid.uuid4()),
                            "company_mapping_quality_name": "Pressure",
                        }
                    ],
                    "potential_mappings": [
                        {
                            "pca_rdl_potential_id": str(uuid.uuid4()),
                            "company_mapping_potential_name": "Start",
                        }
                    ],
                },
            )

        assert response.status_code == 400
        detail = response.json()["detail"]
        assert "Could not save quality mappings" in detail
        assert "Could not save potential mappings" in detail

    def test_save_mappings_unexpected_exception(self, test_client: TestClient, auth_headers):
        with patch.object(MappingService, "save_quality_mappings", side_effect=RuntimeError("boom")):
            response = test_client.put(
                "/api/v1/mappings/doc-version-4",
                headers=auth_headers,
                json={
                    "quality_mappings": [
                        {
                            "pca_rdl_quality_id": str(uuid.uuid4()),
                            "company_mapping_quality_name": "Pressure",
                        }
                    ],
                    "potential_mappings": [],
                },
            )

        assert response.status_code == 500
        assert response.json()["detail"] == "Internal server error"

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

    def test_update_mapping_status_success(self, test_client: TestClient, auth_headers, test_db: Session, test_company, test_user):
        mapping = CompanyMappingQuality(
            pca_rdl_quality_id=str(uuid.uuid4()),
            company_id=test_company.company_id,
            company_mapping_quality_name="Pressure",
            validation_status="needs_review",
            create_by=test_user.user_id,
        )
        test_db.add(mapping)
        test_db.commit()
        test_db.refresh(mapping)

        response = test_client.patch(
            f"/api/v1/mappings/{mapping.company_mapping_quality_id}/validation-status",
            headers=auth_headers,
            params={
                "mapping_type": "quality",
                "validation_status": "validated",
                "confidence_score": 0.9,
            },
        )

        assert response.status_code == 200
        assert "message" in response.json()

    def test_update_mapping_status_not_found(self, test_client: TestClient, auth_headers):
        response = test_client.patch(
            f"/api/v1/mappings/{uuid.uuid4()}/validation-status",
            headers=auth_headers,
            params={"mapping_type": "potential", "validation_status": "rejected"},
        )

        assert response.status_code == 400
        assert "not found" in response.json()["detail"]

    def test_update_mapping_status_unexpected_exception(self, test_client: TestClient, auth_headers):
        with patch.object(
            MappingService, "update_mapping_validation_status", side_effect=RuntimeError("boom")
        ):
            response = test_client.patch(
                f"/api/v1/mappings/{uuid.uuid4()}/validation-status",
                headers=auth_headers,
                params={"mapping_type": "quality", "validation_status": "validated"},
            )

        assert response.status_code == 500
        assert response.json()["detail"] == "Internal server error"

    def test_update_mapping_status_missing_required_query(self, test_client: TestClient, auth_headers):
        response = test_client.patch(
            f"/api/v1/mappings/{uuid.uuid4()}/validation-status",
            headers=auth_headers,
        )

        assert response.status_code == 422
