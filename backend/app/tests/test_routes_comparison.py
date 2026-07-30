"""Coverage-focused tests for app/api/routes/comparison.py — branches (service
errors, not-found, data-traversal paths) not already exercised by
app/tests/integration/test_api.py.
"""
import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.models import (
    Company, User, Document, DocumentHistory,
    PCArdlOntology, PCArdlQuality, PCArdlPotential,
    CompanyMappingQuality, CompanyMappingPotential,
)
from app.services.comparison_service import ComparisonService


def _seed_comparison_data(db: Session, company: Company, user: User):
    """Create a document/version/ontology/quality/potential graph so the standalone
    comparison endpoints (my-classes, class-versions, version-class-data) have real
    rows to traverse."""
    document = Document(
        company_id=company.company_id,
        document_name=f"Comp Doc {uuid.uuid4().hex[:6]}",
        create_by=user.user_id,
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    history = DocumentHistory(
        document_id=document.document_id,
        company_id=company.company_id,
        document_version="1.0",
        content_json={"Title": document.document_name},
        create_by=user.user_id,
    )
    db.add(history)
    db.commit()
    db.refresh(history)

    ontology = PCArdlOntology(
        document_history_id=history.document_history_id,
        pca_rdl_class="Pump",
        pca_rdl_class_uri="http://x/Pump",
        pca_rdl_ontology_version="1.0",
        create_by=user.user_id,
    )
    db.add(ontology)
    db.commit()
    db.refresh(ontology)

    quality_mapped = PCArdlQuality(
        pca_rdl_id=ontology.pca_rdl_id,
        pca_rdl_quality_name="Pressure",
        pca_rdl_quality_uri="http://x/Pressure",
        create_by=user.user_id,
    )
    quality_unmapped = PCArdlQuality(
        pca_rdl_id=ontology.pca_rdl_id,
        pca_rdl_quality_name="Flow",
        pca_rdl_quality_uri="http://x/Flow",
        create_by=user.user_id,
    )
    db.add_all([quality_mapped, quality_unmapped])
    db.commit()
    db.refresh(quality_mapped)
    db.refresh(quality_unmapped)

    potential_mapped = PCArdlPotential(
        pca_rdl_id=ontology.pca_rdl_id,
        pca_rdl_potential_name="Start",
        pca_rdl_potential_uri="http://x/Start",
        create_by=user.user_id,
    )
    potential_unmapped = PCArdlPotential(
        pca_rdl_id=ontology.pca_rdl_id,
        pca_rdl_potential_name="Stop",
        pca_rdl_potential_uri="http://x/Stop",
        create_by=user.user_id,
    )
    db.add_all([potential_mapped, potential_unmapped])
    db.commit()
    db.refresh(potential_mapped)
    db.refresh(potential_unmapped)

    db.add(CompanyMappingQuality(
        pca_rdl_quality_id=quality_mapped.pca_rdl_quality_id,
        company_id=company.company_id,
        company_mapping_quality_name="Internal Pressure",
        company_mapping_quality_uri="http://internal/Pressure",
        company_mapping_quality_data_type="xsd:float",
        company_mapping_quality_unit_type="bar",
        create_by=user.user_id,
    ))
    db.add(CompanyMappingPotential(
        pca_rdl_potential_id=potential_mapped.pca_rdl_potential_id,
        company_id=company.company_id,
        company_mapping_potential_name="Internal Start",
        company_mapping_potential_uri="http://internal/Start",
        company_mapping_potential_return_type="bool",
        create_by=user.user_id,
    ))
    db.commit()

    return document, history, ontology


class TestComparisonRoutes:
    def test_get_my_classes_with_data(self, test_client: TestClient, test_db: Session, auth_headers, test_company, test_user):
        _seed_comparison_data(test_db, test_company, test_user)

        response = test_client.get("/api/v1/comparison/my-classes", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["class_uri"] == "http://x/Pump"
        assert len(data[0]["versions"]) == 1
        assert data[0]["versions"][0]["version"] == "1.0"

    def test_get_class_versions_with_data(self, test_client: TestClient, test_db: Session, auth_headers, test_company, test_user):
        _seed_comparison_data(test_db, test_company, test_user)

        response = test_client.get(
            "/api/v1/comparison/class-versions", headers=auth_headers,
            params={"class_uri": "http://x/Pump", "company_id": test_company.company_id},
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["version"] == "1.0"

    def test_get_version_class_data_history_not_found(self, test_client: TestClient, auth_headers):
        response = test_client.get(
            "/api/v1/comparison/version-class-data", headers=auth_headers,
            params={"version_id": "does-not-exist", "class_uri": "http://x/Pump"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["found"] is False
        assert data["qualities"] == []

    def test_get_version_class_data_ontology_not_found(self, test_client: TestClient, test_db: Session, auth_headers, test_company, test_user):
        _, history, _ = _seed_comparison_data(test_db, test_company, test_user)

        response = test_client.get(
            "/api/v1/comparison/version-class-data", headers=auth_headers,
            params={"version_id": history.document_history_id, "class_uri": "http://x/DoesNotExist"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["found"] is False

    def test_get_version_class_data_found(self, test_client: TestClient, test_db: Session, auth_headers, test_company, test_user):
        _, history, _ = _seed_comparison_data(test_db, test_company, test_user)

        response = test_client.get(
            "/api/v1/comparison/version-class-data", headers=auth_headers,
            params={"version_id": history.document_history_id, "class_uri": "http://x/Pump"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["found"] is True
        assert len(data["qualities"]) == 2
        assert len(data["activities"]) == 2
        mapped_quality = next(q for q in data["qualities"] if q["pca_uri"] == "http://x/Pressure")
        assert mapped_quality["internal_name"] == "Internal Pressure"
        unmapped_quality = next(q for q in data["qualities"] if q["pca_uri"] == "http://x/Flow")
        assert unmapped_quality["internal_name"] is None
        mapped_activity = next(a for a in data["activities"] if a["pca_uri"] == "http://x/Start")
        assert mapped_activity["internal_name"] == "Internal Start"

    def test_export_comparison_success(self, test_client: TestClient, auth_headers, test_db, test_company, test_user):
        document, history, _ = _seed_comparison_data(test_db, test_company, test_user)

        response = test_client.post(
            "/api/v1/comparison/export", headers=auth_headers,
            json={"items": [{
                "company_id": test_company.company_id,
                "document_id": document.document_id,
                "version_id": history.document_history_id,
                "class_uri": "http://x/Pump",
            }]},
        )

        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/csv")
        assert "Internal Pressure" in response.text

    def test_export_comparison_mismatched_company_id_is_skipped(self, test_client: TestClient, auth_headers, test_db, test_company, test_user):
        document, history, _ = _seed_comparison_data(test_db, test_company, test_user)

        response = test_client.post(
            "/api/v1/comparison/export", headers=auth_headers,
            json={"items": [{
                "company_id": str(uuid.uuid4()),  # does not match the seeded document's company
                "document_id": document.document_id,
                "version_id": history.document_history_id,
                "class_uri": "http://x/Pump",
            }]},
        )

        assert response.status_code == 200
        assert response.text == ""  # mismatched company_id caused the only item to be skipped

    def test_export_comparison_missing_items(self, test_client: TestClient, auth_headers):
        response = test_client.post("/api/v1/comparison/export", headers=auth_headers, json={"items": []})

        assert response.status_code == 400
        assert response.json()["detail"] == "At least one item is required"

    def test_export_comparison_error(self, test_client: TestClient, auth_headers, test_db, test_company, test_user):
        document, history, _ = _seed_comparison_data(test_db, test_company, test_user)
        with patch.object(ComparisonService, "get_comparison_export", side_effect=Exception("boom")):
            response = test_client.post(
                "/api/v1/comparison/export", headers=auth_headers,
                json={"items": [{
                    "company_id": test_company.company_id,
                    "document_id": document.document_id,
                    "version_id": history.document_history_id,
                    "class_uri": "http://x/Pump",
                }]},
            )

        assert response.status_code == 500
