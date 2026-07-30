"""Coverage-focused tests for app/api/routes/validation.py — branches (service
errors, GraphDB-unavailable branches, mixed-severity pipeline behavior) not already
exercised by app/tests/integration/test_api.py.
"""
from unittest.mock import patch, AsyncMock

from fastapi.testclient import TestClient

from app.infrastructure.graphdb import graphdb_client


class TestValidationRoutes:

    def test_validate_all_with_mixed_severity_and_uri_check_unavailable(
        self, test_client: TestClient, auth_headers
    ):
        """Drives validate_all() through:
          - a SHACL completeness warning (unmapped quality row),
          - an OWL IRI-format error (malformed internalUri),
          - URI verification raising (GraphDB down) -> uri available=False,
          - which forces the shared-availability Domain/Range layer to skip
            its GraphDB call entirely (the `dr_violations: List[Dict] = []`
            branch), since it reuses the URI layer's availability flag.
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

        assert data["uri"]["available"] is False
        assert data["domain_range"]["available"] is False
        assert data["domain_range"]["violations"] == []

        assert data["owl"]["status"] == "error"
        assert data["shacl"]["status"] == "warning"
        assert data["overall_status"] == "error"

        section_summary = {s["section_id"]: s for s in data["sections"]}
        assert section_summary["s1"]["errorCount"] >= 1
        assert section_summary["s1"]["warningCount"] >= 1
