from unittest.mock import patch

from sqlalchemy.orm import Session

from app.services.mapping_service import MappingService
from app.models.models import (
    Company, PCArdlOntology, PCArdlQuality, PCArdlPotential,
    CompanyMappingQuality, CompanyMappingPotential,
)

CREATE_BY = "test-user"


def _make_company(db: Session, name: str) -> Company:
    company = Company(company_name=name, status="active")
    db.add(company)
    db.commit()
    db.refresh(company)
    return company


def _make_pca_class(db: Session) -> PCArdlOntology:
    pca = PCArdlOntology(
        pca_rdl_class="Centrifugal Pump",
        pca_rdl_class_uri="http://rds.posccaesar.org/ontology/plm/rdl/PCA_100004064",
        pca_rdl_ontology_version="1.0",
        create_by=CREATE_BY,
    )
    db.add(pca)
    db.commit()
    db.refresh(pca)
    return pca


def _make_quality(db: Session, pca: PCArdlOntology) -> PCArdlQuality:
    quality = PCArdlQuality(
        pca_rdl_id=pca.pca_rdl_id, pca_rdl_quality_name="pressure",
        pca_rdl_quality_uri="http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003596",
        create_by=CREATE_BY,
    )
    db.add(quality)
    db.commit()
    db.refresh(quality)
    return quality


def _make_potential(db: Session, pca: PCArdlOntology) -> PCArdlPotential:
    potential = PCArdlPotential(
        pca_rdl_id=pca.pca_rdl_id, pca_rdl_potential_name="Pumping",
        pca_rdl_potential_uri="http://rds.posccaesar.org/ontology/plm/rdl/PCA_100000011",
        create_by=CREATE_BY,
    )
    db.add(potential)
    db.commit()
    db.refresh(potential)
    return potential


class TestQualityMappings:
    """MappingService.save_quality_mappings / get_quality_mappings"""

    def test_save_quality_mappings_new(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        quality = _make_quality(test_db, _make_pca_class(test_db))

        success, message = MappingService.save_quality_mappings(
            test_db, "docver-1", company.company_id,
            [{"pca_rdl_quality_id": quality.pca_rdl_quality_id, "company_mapping_quality_name": "CompanyPressure"}],
            "test-user", "127.0.0.1",
        )

        assert success is True
        rows = test_db.query(CompanyMappingQuality).filter(
            CompanyMappingQuality.company_id == company.company_id
        ).all()
        assert len(rows) == 1
        assert rows[0].company_mapping_quality_name == "CompanyPressure"

    def test_save_quality_mappings_overwrite(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        quality = _make_quality(test_db, _make_pca_class(test_db))
        mapping_payload = [{"pca_rdl_quality_id": quality.pca_rdl_quality_id, "company_mapping_quality_name": "First"}]
        MappingService.save_quality_mappings(test_db, "docver-1", company.company_id, mapping_payload, "test-user", "127.0.0.1")

        mapping_payload = [{"pca_rdl_quality_id": quality.pca_rdl_quality_id, "company_mapping_quality_name": "Second"}]
        success, message = MappingService.save_quality_mappings(
            test_db, "docver-1", company.company_id, mapping_payload, "test-user", "127.0.0.1"
        )

        assert success is True
        rows = test_db.query(CompanyMappingQuality).filter(
            CompanyMappingQuality.company_id == company.company_id
        ).all()
        assert len(rows) == 1
        assert rows[0].company_mapping_quality_name == "Second"

    def test_save_quality_mappings_empty(self, test_db: Session):
        """An empty mappings list only deletes rows matching the incoming IDs (none) —
        it is a no-op, not a clear-all: existing mappings are left untouched."""
        company = _make_company(test_db, "Company A")
        quality = _make_quality(test_db, _make_pca_class(test_db))
        MappingService.save_quality_mappings(
            test_db, "docver-1", company.company_id,
            [{"pca_rdl_quality_id": quality.pca_rdl_quality_id, "company_mapping_quality_name": "Existing"}],
            "test-user", "127.0.0.1",
        )

        success, message = MappingService.save_quality_mappings(
            test_db, "docver-1", company.company_id, [], "test-user", "127.0.0.1"
        )

        assert success is True
        rows = test_db.query(CompanyMappingQuality).filter(
            CompanyMappingQuality.company_id == company.company_id
        ).all()
        assert len(rows) == 1
        assert rows[0].company_mapping_quality_name == "Existing"

    def test_get_quality_mappings_found(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        quality = _make_quality(test_db, _make_pca_class(test_db))
        MappingService.save_quality_mappings(
            test_db, "docver-1", company.company_id,
            [{"pca_rdl_quality_id": quality.pca_rdl_quality_id, "company_mapping_quality_name": "CompanyPressure"}],
            "test-user", "127.0.0.1",
        )

        results = MappingService.get_quality_mappings(test_db, "docver-1", company.company_id)

        assert len(results) == 1
        assert results[0]["company_mapping_quality_name"] == "CompanyPressure"

    def test_get_quality_mappings_not_found(self, test_db: Session):
        company = _make_company(test_db, "Company A")

        results = MappingService.get_quality_mappings(test_db, "docver-1", company.company_id)

        assert results == []

    def test_get_quality_mappings_wrong_company(self, test_db: Session):
        company_a = _make_company(test_db, "Company A")
        company_b = _make_company(test_db, "Company B")
        quality = _make_quality(test_db, _make_pca_class(test_db))
        MappingService.save_quality_mappings(
            test_db, "docver-1", company_a.company_id,
            [{"pca_rdl_quality_id": quality.pca_rdl_quality_id, "company_mapping_quality_name": "CompanyAPressure"}],
            "test-user", "127.0.0.1",
        )

        results = MappingService.get_quality_mappings(test_db, "docver-1", company_b.company_id)

        assert results == []

    def test_save_quality_mappings_skips_entry_without_id(self, test_db: Session):
        """A mapping dict lacking pca_rdl_quality_id is skipped by the per-row loop
        (not just excluded from the bulk-delete filter)."""
        company = _make_company(test_db, "Company A")
        quality = _make_quality(test_db, _make_pca_class(test_db))

        success, message = MappingService.save_quality_mappings(
            test_db, "docver-1", company.company_id,
            [
                {"company_mapping_quality_name": "NoId"},
                {"pca_rdl_quality_id": quality.pca_rdl_quality_id, "company_mapping_quality_name": "HasId"},
            ],
            "test-user", "127.0.0.1",
        )

        assert success is True
        rows = test_db.query(CompanyMappingQuality).filter(
            CompanyMappingQuality.company_id == company.company_id
        ).all()
        assert len(rows) == 1
        assert rows[0].company_mapping_quality_name == "HasId"

    def test_save_quality_mappings_skips_unknown_pca_quality(self, test_db: Session):
        company = _make_company(test_db, "Company A")

        success, message = MappingService.save_quality_mappings(
            test_db, "docver-1", company.company_id,
            [{"pca_rdl_quality_id": "nonexistent-quality-id", "company_mapping_quality_name": "Ghost"}],
            "test-user", "127.0.0.1",
        )

        assert success is True
        rows = test_db.query(CompanyMappingQuality).filter(
            CompanyMappingQuality.company_id == company.company_id
        ).all()
        assert rows == []

    def test_save_quality_mappings_exception_rollback(self, test_db: Session):
        """An unconvertible confidence_score raises inside the loop before commit,
        triggering the rollback/error-audit/failure-return branch."""
        company = _make_company(test_db, "Company A")
        quality = _make_quality(test_db, _make_pca_class(test_db))

        success, message = MappingService.save_quality_mappings(
            test_db, "docver-1", company.company_id,
            [{"pca_rdl_quality_id": quality.pca_rdl_quality_id, "confidence_score": "not-a-number"}],
            "test-user", "127.0.0.1",
        )

        assert success is False
        assert "Error saving quality mappings" in message
        rows = test_db.query(CompanyMappingQuality).filter(
            CompanyMappingQuality.company_id == company.company_id
        ).all()
        assert rows == []

    def test_get_quality_mappings_exception(self, test_db: Session):
        company = _make_company(test_db, "Company A")

        with patch.object(test_db, "query", side_effect=Exception("db down")):
            results = MappingService.get_quality_mappings(test_db, "docver-1", company.company_id)

        assert results == []


class TestPotentialMappings:
    """MappingService.save_potential_mappings / get_potential_mappings"""

    def test_save_potential_mappings_new(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        potential = _make_potential(test_db, _make_pca_class(test_db))

        success, message = MappingService.save_potential_mappings(
            test_db, "docver-1", company.company_id,
            [{"pca_rdl_potential_id": potential.pca_rdl_potential_id, "company_mapping_potential_name": "CompanyPumping"}],
            "test-user", "127.0.0.1",
        )

        assert success is True
        rows = test_db.query(CompanyMappingPotential).filter(
            CompanyMappingPotential.company_id == company.company_id
        ).all()
        assert len(rows) == 1
        assert rows[0].company_mapping_potential_name == "CompanyPumping"

    def test_save_potential_mappings_overwrite(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        potential = _make_potential(test_db, _make_pca_class(test_db))
        MappingService.save_potential_mappings(
            test_db, "docver-1", company.company_id,
            [{"pca_rdl_potential_id": potential.pca_rdl_potential_id, "company_mapping_potential_name": "First"}],
            "test-user", "127.0.0.1",
        )

        success, message = MappingService.save_potential_mappings(
            test_db, "docver-1", company.company_id,
            [{"pca_rdl_potential_id": potential.pca_rdl_potential_id, "company_mapping_potential_name": "Second"}],
            "test-user", "127.0.0.1",
        )

        assert success is True
        rows = test_db.query(CompanyMappingPotential).filter(
            CompanyMappingPotential.company_id == company.company_id
        ).all()
        assert len(rows) == 1
        assert rows[0].company_mapping_potential_name == "Second"

    def test_get_potential_mappings_found(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        potential = _make_potential(test_db, _make_pca_class(test_db))
        MappingService.save_potential_mappings(
            test_db, "docver-1", company.company_id,
            [{"pca_rdl_potential_id": potential.pca_rdl_potential_id, "company_mapping_potential_name": "CompanyPumping"}],
            "test-user", "127.0.0.1",
        )

        results = MappingService.get_potential_mappings(test_db, "docver-1", company.company_id)

        assert len(results) == 1
        assert results[0]["company_mapping_potential_name"] == "CompanyPumping"

    def test_get_potential_mappings_not_found(self, test_db: Session):
        company = _make_company(test_db, "Company A")

        results = MappingService.get_potential_mappings(test_db, "docver-1", company.company_id)

        assert results == []

    def test_save_potential_mappings_skips_entry_without_id(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        potential = _make_potential(test_db, _make_pca_class(test_db))

        success, message = MappingService.save_potential_mappings(
            test_db, "docver-1", company.company_id,
            [
                {"company_mapping_potential_name": "NoId"},
                {"pca_rdl_potential_id": potential.pca_rdl_potential_id, "company_mapping_potential_name": "HasId"},
            ],
            "test-user", "127.0.0.1",
        )

        assert success is True
        rows = test_db.query(CompanyMappingPotential).filter(
            CompanyMappingPotential.company_id == company.company_id
        ).all()
        assert len(rows) == 1
        assert rows[0].company_mapping_potential_name == "HasId"

    def test_save_potential_mappings_skips_unknown_pca_potential(self, test_db: Session):
        company = _make_company(test_db, "Company A")

        success, message = MappingService.save_potential_mappings(
            test_db, "docver-1", company.company_id,
            [{"pca_rdl_potential_id": "nonexistent-potential-id", "company_mapping_potential_name": "Ghost"}],
            "test-user", "127.0.0.1",
        )

        assert success is True
        rows = test_db.query(CompanyMappingPotential).filter(
            CompanyMappingPotential.company_id == company.company_id
        ).all()
        assert rows == []

    def test_save_potential_mappings_exception_rollback(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        potential = _make_potential(test_db, _make_pca_class(test_db))

        success, message = MappingService.save_potential_mappings(
            test_db, "docver-1", company.company_id,
            [{"pca_rdl_potential_id": potential.pca_rdl_potential_id, "confidence_score": "not-a-number"}],
            "test-user", "127.0.0.1",
        )

        assert success is False
        assert "Error saving potential mappings" in message
        rows = test_db.query(CompanyMappingPotential).filter(
            CompanyMappingPotential.company_id == company.company_id
        ).all()
        assert rows == []

    def test_get_potential_mappings_exception(self, test_db: Session):
        company = _make_company(test_db, "Company A")

        with patch.object(test_db, "query", side_effect=Exception("db down")):
            results = MappingService.get_potential_mappings(test_db, "docver-1", company.company_id)

        assert results == []


class TestUpdateValidationStatus:
    """MappingService.update_mapping_validation_status"""

    def test_update_validation_status_success(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        quality = _make_quality(test_db, _make_pca_class(test_db))
        MappingService.save_quality_mappings(
            test_db, "docver-1", company.company_id,
            [{"pca_rdl_quality_id": quality.pca_rdl_quality_id, "company_mapping_quality_name": "CompanyPressure"}],
            "test-user", "127.0.0.1",
        )
        mapping = test_db.query(CompanyMappingQuality).filter(
            CompanyMappingQuality.company_id == company.company_id
        ).first()

        success, message = MappingService.update_mapping_validation_status(
            test_db, mapping.company_mapping_quality_id, "quality", "valid",
            confidence_score=0.9, user_id="test-user", ip_address="127.0.0.1",
        )

        assert success is True
        test_db.refresh(mapping)
        assert mapping.validation_status == "valid"
        assert mapping.confidence_score == 0.9

    def test_update_validation_status_not_found(self, test_db: Session):
        success, message = MappingService.update_mapping_validation_status(
            test_db, "nonexistent-id", "quality", "valid",
            user_id="test-user", ip_address="127.0.0.1",
        )

        assert success is False
        assert "not found" in message.lower()

    def test_update_validation_status_potential_type(self, test_db: Session):
        """mapping_type != 'quality' takes the CompanyMappingPotential lookup branch."""
        company = _make_company(test_db, "Company A")
        potential = _make_potential(test_db, _make_pca_class(test_db))
        MappingService.save_potential_mappings(
            test_db, "docver-1", company.company_id,
            [{"pca_rdl_potential_id": potential.pca_rdl_potential_id, "company_mapping_potential_name": "CompanyPumping"}],
            "test-user", "127.0.0.1",
        )
        mapping = test_db.query(CompanyMappingPotential).filter(
            CompanyMappingPotential.company_id == company.company_id
        ).first()

        success, message = MappingService.update_mapping_validation_status(
            test_db, mapping.company_mapping_potential_id, "potential", "valid",
            confidence_score=0.8, user_id="test-user", ip_address="127.0.0.1",
        )

        assert success is True
        test_db.refresh(mapping)
        assert mapping.validation_status == "valid"
        assert mapping.confidence_score == 0.8

    def test_update_validation_status_exception_rollback(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        quality = _make_quality(test_db, _make_pca_class(test_db))
        MappingService.save_quality_mappings(
            test_db, "docver-1", company.company_id,
            [{"pca_rdl_quality_id": quality.pca_rdl_quality_id, "company_mapping_quality_name": "CompanyPressure"}],
            "test-user", "127.0.0.1",
        )
        mapping = test_db.query(CompanyMappingQuality).filter(
            CompanyMappingQuality.company_id == company.company_id
        ).first()

        with patch.object(test_db, "commit", side_effect=Exception("db error")):
            success, message = MappingService.update_mapping_validation_status(
                test_db, mapping.company_mapping_quality_id, "quality", "valid",
                user_id="test-user", ip_address="127.0.0.1",
            )

        assert success is False
        assert "Error updating mapping status" in message
