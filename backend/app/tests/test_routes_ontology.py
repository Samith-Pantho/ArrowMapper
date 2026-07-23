"""Coverage-focused tests for app/api/routes/ontology.py — branches (permission-denied,
not-found, GraphDB-unavailable/error branches) not already exercised by
app/tests/integration/test_api.py.
"""
import os
import tempfile
import uuid

import pytest
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.models import Company, User, OntologyFile
from app.shared.auth_utils import hash_password, create_access_token
from app.services.ontology_service import OntologyService
from app.infrastructure.graphdb import graphdb_client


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


class TestOntologyRoutes:

    def test_get_ontology_status_service_raises(self, test_client: TestClient, auth_headers):
        """OntologyService.get_ontology_status normally swallows all errors itself and
        returns {'status': 'unavailable', ...}; to reach the route's own except branch
        we replace the service call entirely so an exception escapes it."""
        with patch.object(OntologyService, "get_ontology_status", side_effect=RuntimeError("boom")):
            response = test_client.get("/api/v1/ontology/status", headers=auth_headers)

        assert response.status_code == 500
        assert response.json()["detail"] == "Failed to retrieve ontology status"

    # ── /load ──────────────────────────────────────────────────────────

    def test_load_ontology_success(self, test_client: TestClient, test_db: Session):
        company = _make_company(test_db)
        admin = _make_user(test_db, company, role="admin")

        result = {
            "success": True,
            "message": "PCA RDL ontology loaded successfully.",
            "pca_rdl_version": "1.0",
            "classes": 1,
            "qualities": 1,
            "activities": 1,
            "replaced_classes": 0,
            "checked_graphs": 0,
        }
        with patch.object(
            OntologyService, "load_pca_rdl_ontology", new=AsyncMock(return_value=result)
        ), patch.object(
            OntologyService, "refresh_pca_rdl_version", new=AsyncMock(return_value="1.0")
        ):
            response = test_client.post(
                "/api/v1/ontology/load",
                headers=_headers_for(admin),
                files={"pca_file": ("test.ttl", b"@prefix x: <http://x/> .", "text/turtle")},
                data={"source": "manual upload", "named_graph": "http://example.org/g1"},
            )

        assert response.status_code == 200
        assert response.json() == result

    def test_load_ontology_version_refresh_noncritical_failure(self, test_client: TestClient, test_db: Session):
        """refresh_pca_rdl_version failing after a successful load is non-critical —
        the endpoint still returns success."""
        company = _make_company(test_db)
        admin = _make_user(test_db, company, role="admin")

        result = {"success": True, "message": "ok", "pca_rdl_version": None}
        with patch.object(
            OntologyService, "load_pca_rdl_ontology", new=AsyncMock(return_value=result)
        ), patch.object(
            OntologyService, "refresh_pca_rdl_version", new=AsyncMock(side_effect=RuntimeError("unreachable"))
        ):
            response = test_client.post(
                "/api/v1/ontology/load",
                headers=_headers_for(admin),
                files={"pca_file": ("test.ttl", b"data", "text/turtle")},
                data={"source": "manual upload", "named_graph": "http://example.org/g1"},
            )

        assert response.status_code == 200
        assert response.json() == result

    def test_load_ontology_failure(self, test_client: TestClient, test_db: Session):
        company = _make_company(test_db)
        admin = _make_user(test_db, company, role="admin")

        with patch.object(
            OntologyService, "load_pca_rdl_ontology",
            new=AsyncMock(side_effect=RuntimeError("upload failed")),
        ):
            response = test_client.post(
                "/api/v1/ontology/load",
                headers=_headers_for(admin),
                files={"pca_file": ("test.ttl", b"data", "text/turtle")},
                data={"source": "manual upload", "named_graph": "http://example.org/g1"},
            )

        assert response.status_code == 500
        assert response.json()["detail"] == "Failed to load ontology"

    def test_load_ontology_requires_admin(self, test_client: TestClient, auth_headers):
        response = test_client.post(
            "/api/v1/ontology/load",
            headers=auth_headers,
            files={"pca_file": ("test.ttl", b"data", "text/turtle")},
            data={"source": "manual upload", "named_graph": "http://example.org/g1"},
        )

        assert response.status_code == 403

    # ── /pca-rdl/version ─────────────────────────────────────────────

    def test_get_pca_rdl_version_error(self, test_client: TestClient, auth_headers):
        with patch.object(
            OntologyService, "refresh_pca_rdl_version", new=AsyncMock(side_effect=RuntimeError("boom"))
        ):
            response = test_client.get("/api/v1/ontology/pca-rdl/version", headers=auth_headers)

        assert response.status_code == 500
        assert response.json()["detail"] == "Failed to fetch ontology version"

    # ── /pca-rdl/qualities (entirely untested previously) ────────────

    def test_get_pca_rdl_qualities_success(self, test_client: TestClient, auth_headers):
        qualities = [{"uri": "http://x/q1", "label": "Q1"}]
        with patch.object(graphdb_client, "get_pca_qualities", new=AsyncMock(return_value=qualities)):
            response = test_client.get(
                "/api/v1/ontology/pca-rdl/qualities",
                headers=auth_headers,
                params={"pca_class_uri": "http://x/C1"},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1
        assert data["qualities"] == qualities

    def test_get_pca_rdl_qualities_missing_param(self, test_client: TestClient, auth_headers):
        response = test_client.get("/api/v1/ontology/pca-rdl/qualities", headers=auth_headers)

        assert response.status_code == 422

    # ── /pca-rdl/activities (entirely untested previously) ───────────

    def test_get_pca_rdl_activities_success(self, test_client: TestClient, auth_headers):
        activities = [{"uri": "http://x/a1", "label": "A1"}]
        with patch.object(graphdb_client, "get_pca_activities", new=AsyncMock(return_value=activities)):
            response = test_client.get(
                "/api/v1/ontology/pca-rdl/activities",
                headers=auth_headers,
                params={"pca_class_uri": "http://x/C1"},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 1
        assert data["activities"] == activities

    # ── /custom-status (entirely untested previously) ─────────────────

    def test_get_custom_ontology_status_success(self, test_client: TestClient, auth_headers):
        status_payload = {"classes": 1, "qualities": 2, "activities": 3}
        with patch.object(
            graphdb_client, "get_custom_ontology_status", new=AsyncMock(return_value=status_payload)
        ):
            response = test_client.get(
                "/api/v1/ontology/custom-status",
                headers=auth_headers,
                params={"named_graph": "http://x/g1", "repository": "ido"},
            )

        assert response.status_code == 200
        assert response.json() == status_payload

    def test_get_custom_ontology_status_missing_param(self, test_client: TestClient, auth_headers):
        response = test_client.get("/api/v1/ontology/custom-status", headers=auth_headers)

        assert response.status_code == 422

    # ── /class-mappings (entirely untested previously) ────────────────

    def test_get_class_mappings_success(self, test_client: TestClient, auth_headers):
        result = {"qualities": [{"uri": "http://x/q1"}], "activities": []}
        with patch.object(OntologyService, "get_class_mappings", new=AsyncMock(return_value=result)):
            response = test_client.get(
                "/api/v1/ontology/class-mappings",
                headers=auth_headers,
                params={"class_uri": "http://x/C1"},
            )

        assert response.status_code == 200
        assert response.json() == result

    # ── Shared "except HTTPException: raise" / "except Exception" ─────
    # branches across the simple read-only GraphDB-backed endpoints.
    # These branches can only be reached if the service call itself raises
    # (the real service methods always catch internally) so the service
    # method is replaced outright to simulate both failure shapes.

    @pytest.mark.parametrize(
        "url,params,service_obj,service_method",
        [
            ("/api/v1/ontology/pca-rdl/classes", {}, OntologyService, "get_pca_classes"),
            ("/api/v1/ontology/pca-rdl/qualities", {"pca_class_uri": "http://x/C1"}, OntologyService, "get_pca_qualities"),
            ("/api/v1/ontology/pca-rdl/activities", {"pca_class_uri": "http://x/C1"}, OntologyService, "get_pca_activities"),
            ("/api/v1/ontology/named-graphs", {}, OntologyService, "get_named_graphs"),
            ("/api/v1/ontology/custom-status", {"named_graph": "http://x/g1"}, OntologyService, "get_custom_ontology_status"),
            ("/api/v1/ontology/pca-rdl/all-qualities", {}, OntologyService, "get_all_qualities"),
            ("/api/v1/ontology/pca-rdl/all-activities", {}, OntologyService, "get_all_activities"),
            ("/api/v1/ontology/mapped-classes", {}, OntologyService, "get_all_mapped_classes"),
            ("/api/v1/ontology/mapped-classes-with-labels", {}, OntologyService, "get_all_mapped_classes_with_labels"),
            ("/api/v1/ontology/class-mappings", {"class_uri": "http://x/C1"}, OntologyService, "get_class_mappings"),
        ],
    )
    def test_ontology_httpexception_passthrough(
        self, test_client: TestClient, auth_headers, url, params, service_obj, service_method
    ):
        from fastapi import HTTPException

        with patch.object(
            service_obj, service_method,
            new=AsyncMock(side_effect=HTTPException(status_code=418, detail="teapot")),
        ):
            response = test_client.get(url, headers=auth_headers, params=params)

        assert response.status_code == 418
        assert response.json()["detail"] == "teapot"

    @pytest.mark.parametrize(
        "url,params,service_obj,service_method",
        [
            ("/api/v1/ontology/pca-rdl/classes", {}, OntologyService, "get_pca_classes"),
            ("/api/v1/ontology/pca-rdl/qualities", {"pca_class_uri": "http://x/C1"}, OntologyService, "get_pca_qualities"),
            ("/api/v1/ontology/pca-rdl/activities", {"pca_class_uri": "http://x/C1"}, OntologyService, "get_pca_activities"),
            ("/api/v1/ontology/named-graphs", {}, OntologyService, "get_named_graphs"),
            ("/api/v1/ontology/custom-status", {"named_graph": "http://x/g1"}, OntologyService, "get_custom_ontology_status"),
            ("/api/v1/ontology/pca-rdl/all-qualities", {}, OntologyService, "get_all_qualities"),
            ("/api/v1/ontology/pca-rdl/all-activities", {}, OntologyService, "get_all_activities"),
            ("/api/v1/ontology/mapped-classes", {}, OntologyService, "get_all_mapped_classes"),
            ("/api/v1/ontology/mapped-classes-with-labels", {}, OntologyService, "get_all_mapped_classes_with_labels"),
            ("/api/v1/ontology/class-mappings", {"class_uri": "http://x/C1"}, OntologyService, "get_class_mappings"),
        ],
    )
    def test_ontology_generic_exception(
        self, test_client: TestClient, auth_headers, url, params, service_obj, service_method
    ):
        with patch.object(
            service_obj, service_method, new=AsyncMock(side_effect=RuntimeError("boom")),
        ):
            response = test_client.get(url, headers=auth_headers, params=params)

        assert response.status_code == 500
        assert response.json()["detail"] == "Internal server error"

    # ── /generate ───────────────────────────────────────────────────

    def test_generate_ontology_missing_name(self, test_client: TestClient, test_db: Session):
        company = _make_company(test_db)
        admin = _make_user(test_db, company, role="admin")

        response = test_client.post(
            "/api/v1/ontology/generate",
            headers=_headers_for(admin),
            json={"name": "   ", "mapped_classes": [{"classUri": "http://x/C1"}]},
        )

        assert response.status_code == 400
        assert "name is required" in response.json()["detail"]

    def test_generate_ontology_missing_mapped_classes(self, test_client: TestClient, test_db: Session):
        company = _make_company(test_db)
        admin = _make_user(test_db, company, role="admin")

        response = test_client.post(
            "/api/v1/ontology/generate",
            headers=_headers_for(admin),
            json={"name": "My Ontology", "mapped_classes": []},
        )

        assert response.status_code == 400
        assert "At least one mapped class" in response.json()["detail"]

    def test_generate_ontology_success(self, test_client: TestClient, test_db: Session):
        company = _make_company(test_db)
        admin = _make_user(test_db, company, role="admin")

        result = {"file_id": "f1", "file_name": "x.ttl", "message": "Ontology 'My Ontology' generated successfully."}
        with patch.object(OntologyService, "generate_ontology_file", return_value=result):
            response = test_client.post(
                "/api/v1/ontology/generate",
                headers=_headers_for(admin),
                json={
                    "name": "My Ontology",
                    "mapped_classes": [
                        {
                            "classUri": "http://x/C1",
                            "classLabel": "C1",
                            "qualities": [{"uri": "http://x/q1", "label": "Q1"}],
                            "activities": [],
                        }
                    ],
                },
            )

        assert response.status_code == 200
        assert response.json() == result

    def test_generate_ontology_failure(self, test_client: TestClient, test_db: Session):
        company = _make_company(test_db)
        admin = _make_user(test_db, company, role="admin")

        with patch.object(OntologyService, "generate_ontology_file", side_effect=RuntimeError("disk full")):
            response = test_client.post(
                "/api/v1/ontology/generate",
                headers=_headers_for(admin),
                json={
                    "name": "My Ontology",
                    "mapped_classes": [{"classUri": "http://x/C1"}],
                },
            )

        assert response.status_code == 500
        assert "disk full" in response.json()["detail"]

    def test_generate_ontology_requires_admin(self, test_client: TestClient, auth_headers):
        response = test_client.post(
            "/api/v1/ontology/generate",
            headers=auth_headers,
            json={"name": "x", "mapped_classes": [{"classUri": "http://x/C1"}]},
        )

        assert response.status_code == 403

    # ── /download/{file_id} ─────────────────────────────────────────

    def test_download_ontology_file_success(self, test_client: TestClient, test_db: Session):
        company = _make_company(test_db)
        admin = _make_user(test_db, company, role="admin")

        fd, path = tempfile.mkstemp(suffix=".ttl")
        os.close(fd)
        with open(path, "w", encoding="utf-8") as f:
            f.write("@prefix x: <http://x/> .\n")

        record = OntologyFile(
            file_name="generated.ttl",
            file_path=path,
            created_by=admin.user_id,
            created_by_name=admin.full_name,
        )
        test_db.add(record)
        test_db.commit()
        test_db.refresh(record)

        try:
            response = test_client.get(
                f"/api/v1/ontology/download/{record.file_id}", headers=_headers_for(admin)
            )

            assert response.status_code == 200
            assert response.headers["content-type"].startswith("text/turtle")
            assert b"@prefix x" in response.content
        finally:
            os.remove(path)

    def test_download_ontology_file_not_found(self, test_client: TestClient, test_db: Session):
        company = _make_company(test_db)
        admin = _make_user(test_db, company, role="admin")

        response = test_client.get(
            f"/api/v1/ontology/download/{uuid.uuid4()}", headers=_headers_for(admin)
        )

        assert response.status_code == 404

    def test_download_ontology_file_missing_on_disk(self, test_client: TestClient, test_db: Session):
        company = _make_company(test_db)
        admin = _make_user(test_db, company, role="admin")

        record = OntologyFile(
            file_name="gone.ttl",
            file_path="/nonexistent/path/gone.ttl",
            created_by=admin.user_id,
            created_by_name=admin.full_name,
        )
        test_db.add(record)
        test_db.commit()
        test_db.refresh(record)

        response = test_client.get(
            f"/api/v1/ontology/download/{record.file_id}", headers=_headers_for(admin)
        )

        assert response.status_code == 404

    def test_download_ontology_file_requires_admin(self, test_client: TestClient, auth_headers):
        response = test_client.get(f"/api/v1/ontology/download/{uuid.uuid4()}", headers=auth_headers)

        assert response.status_code == 403
