import uuid

from sqlalchemy.orm import Session

from app.services.review_service import ReviewService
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
        pca_rdl_ontology_version="1.0", create_by=CREATE_BY,
    )
    db.add(pca)
    db.commit()
    db.refresh(pca)
    return pca


def _make_quality_mapping(db: Session, pca: PCArdlOntology, company: Company, name: str, status: str):
    quality = PCArdlQuality(
        pca_rdl_id=pca.pca_rdl_id, pca_rdl_quality_name="pressure",
        pca_rdl_quality_uri=f"http://rds.posccaesar.org/ontology/plm/rdl/PCA_{uuid.uuid4().hex}",
        create_by=CREATE_BY,
    )
    db.add(quality)
    db.commit()
    db.refresh(quality)
    mapping = CompanyMappingQuality(
        pca_rdl_quality_id=quality.pca_rdl_quality_id, company_id=company.company_id,
        company_mapping_quality_name=name, validation_status=status,
        confidence_score=0.5, create_by=CREATE_BY,
    )
    db.add(mapping)
    db.commit()
    return mapping


def _make_potential_mapping(db: Session, pca: PCArdlOntology, company: Company, name: str, status: str):
    potential = PCArdlPotential(
        pca_rdl_id=pca.pca_rdl_id, pca_rdl_potential_name="Pumping",
        pca_rdl_potential_uri=f"http://rds.posccaesar.org/ontology/plm/rdl/PCA_{uuid.uuid4().hex}",
        create_by=CREATE_BY,
    )
    db.add(potential)
    db.commit()
    db.refresh(potential)
    mapping = CompanyMappingPotential(
        pca_rdl_potential_id=potential.pca_rdl_potential_id, company_id=company.company_id,
        company_mapping_potential_name=name, validation_status=status,
        confidence_score=0.5, create_by=CREATE_BY,
    )
    db.add(mapping)
    db.commit()
    return mapping


class TestGetReviewQueue:
    """ReviewService.get_review_queue"""

    def test_get_review_queue_with_items(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        pca = _make_pca_class(test_db)
        _make_quality_mapping(test_db, pca, company, "NeedsReviewQuality", "needs_review")
        _make_quality_mapping(test_db, pca, company, "ValidQuality", "valid")
        _make_potential_mapping(test_db, pca, company, "NeedsReviewPotential", "needs_review")

        queue = ReviewService.get_review_queue(test_db, company.company_id)

        assert len(queue) == 2
        names = {item["name"] for item in queue}
        assert names == {"NeedsReviewQuality", "NeedsReviewPotential"}
        assert {item["type"] for item in queue} == {"quality", "potential"}

    def test_get_review_queue_empty(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        pca = _make_pca_class(test_db)
        _make_quality_mapping(test_db, pca, company, "ValidQuality", "valid")

        queue = ReviewService.get_review_queue(test_db, company.company_id)

        assert queue == []

    def test_get_review_queue_company_scoped(self, test_db: Session):
        company_a = _make_company(test_db, "Company A")
        company_b = _make_company(test_db, "Company B")
        pca = _make_pca_class(test_db)
        _make_quality_mapping(test_db, pca, company_a, "CompanyANeedsReview", "needs_review")

        queue_b = ReviewService.get_review_queue(test_db, company_b.company_id)

        assert queue_b == []
