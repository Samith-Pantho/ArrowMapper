"""Coverage-focused tests for app/api/routes/validation.py — branches (service
errors, GraphDB-unavailable branches, mixed-severity pipeline behavior) not already
exercised by app/tests/integration/test_api.py.
"""
from unittest.mock import patch, AsyncMock

from fastapi.testclient import TestClient

from app.infrastructure.graphdb import graphdb_client
from app.services.validation_service import ValidationService


class TestValidationRoutes:

    def test_validate_all_with_mixed_severity_and_uri_check_unavailable(
        self, test_client: TestClient, auth_headers
    ):
        """Drives validate_all() through:
          - a Completeness warning (unmapped quality row),
          - an IRI Syntax error (malformed internalUri),
          - Term Existence raising (GraphDB down) -> available=False,
          - which forces the shared-availability Applicability layer to skip
            its GraphDB call entirely (the `applicability_violations: List[Dict] = []`
            branch), since it reuses the Term Existence layer's availability flag.
        Also exercises the per-section violation-counting loop for both the
        'warning' and default-'error' severities.
        """
        section = {
            "id": "s1",
            "pcaClass": None,
            "qualities": [
                {
                    "id": "q1",
                    "pcaName": "Pressure",
                    "pcaUri": "http://x/Pressure",
                    "internalName": "",
                    "internalUri": "not a uri",
                    "internalUnit": "",
                    "dataType": "",
                }
            ],
            "activities": [],
        }

        with patch.object(
            graphdb_client, "verify_uri_exists",
            new=AsyncMock(side_effect=ConnectionError("GraphDB unreachable")),
        ):
            response = test_client.post(
                "/api/v1/validation/validate", headers=auth_headers, json={"sections": [section]},
            )

        assert response.status_code == 200
        data = response.json()

        assert data["term_existence"]["available"] is False
        assert data["applicability"]["available"] is False
        assert data["applicability"]["violations"] == []

        assert data["iri_syntax"]["status"] == "error"
        assert data["completeness"]["status"] == "warning"
        assert data["overall_status"] == "error"

        section_summary = {s["section_id"]: s for s in data["sections"]}
        assert section_summary["s1"]["errorCount"] >= 1
        assert section_summary["s1"]["warningCount"] >= 1

    def test_validate_all_is_incomplete_when_graphdb_down_and_no_errors(
        self, test_client: TestClient, auth_headers
    ):
        """A clean document validated while GraphDB is unreachable must not be
        reported as 'pass': Term Existence and Applicability never ran, so the
        overall status is 'incomplete' (and Save stays blocked in the editor)."""
        section = {
            "id": "s1",
            "pcaClass": {"pcaUri": "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100004064",
                         "pcaName": "Centrifugal Pump"},
            "qualities": [{
                "id": "q1", "pcaName": "pressure",
                "pcaUri": "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003596",
                "internalName": "P", "internalUri": "http://company.example.org/p",
                "internalUnit": "bar", "dataType": "float",
            }],
            "activities": [],
        }
        with patch.object(
            graphdb_client, "verify_uri_exists",
            new=AsyncMock(side_effect=ConnectionError("GraphDB unreachable")),
        ):
            response = test_client.post(
                "/api/v1/validation/validate", headers=auth_headers, json={"sections": [section]},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["completeness"]["status"] == "pass"
        assert data["iri_syntax"]["status"] == "pass"
        assert data["term_existence"]["status"] == "unavailable"
        assert data["applicability"]["status"] == "unavailable"
        assert data["overall_status"] == "incomplete"

    def test_validate_all_accepts_editor_pca_class_shape(
        self, test_client: TestClient, auth_headers
    ):
        """The editor sends pcaClass as {classUri, classLabel}. The request
        model maps it to pcaUri/pcaName so the class URI is checked by Term
        Existence and the section is not skipped by Applicability."""
        class_uri = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100004064"
        section = {
            "id": "s1",
            "pcaClass": {"classUri": class_uri, "classLabel": "Centrifugal Pump"},
            "qualities": [{
                "id": "q1", "pcaName": "pressure",
                "pcaUri": "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003596",
                "internalName": "P", "internalUri": "http://company.example.org/p",
                "internalUnit": "bar", "dataType": "float",
            }],
            "activities": [],
        }
        verify = AsyncMock(side_effect=lambda uris: {u: True for u in uris})
        applicability = AsyncMock(return_value={"valid_qualities": set(), "valid_activities": set()})

        with patch.object(graphdb_client, "verify_uri_exists", new=verify), \
             patch.object(graphdb_client, "check_class_property_applicability", new=applicability):
            response = test_client.post(
                "/api/v1/validation/validate", headers=auth_headers, json={"sections": [section]},
            )

        assert response.status_code == 200
        data = response.json()
        assert class_uri in verify.call_args.args[0]
        assert applicability.called
        assert data["applicability"]["status"] == "warning"
        assert {v["field"] for v in data["applicability"]["violations"]} == {"pcaUri", "internalUri"}
        assert all("Centrifugal Pump" in v["title"] for v in data["applicability"]["violations"])

    # ── Inline row validation ─────────────────────────────────────────

    def test_validate_inline_mappings_unexpected_exception(self, test_client: TestClient, auth_headers):
        with patch.object(ValidationService, "validate_inline_mappings", side_effect=RuntimeError("boom")):
            response = test_client.post(
                "/api/v1/validation/some-doc/validate-inline",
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
                "/api/v1/validation/some-doc/validate-inline",
                headers=auth_headers,
                json=[],
            )

        assert response.status_code == 418
        assert response.json()["detail"] == "teapot"
