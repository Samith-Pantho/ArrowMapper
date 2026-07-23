import csv
import io
import uuid

from sqlalchemy.orm import Session

from app.services.comparison_service import ComparisonService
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


def _make_pca_class(db: Session, class_name: str, class_uri: str) -> PCArdlOntology:
    pca = PCArdlOntology(
        pca_rdl_class=class_name,
        pca_rdl_class_uri=class_uri,
        pca_rdl_ontology_version="1.0",
        create_by=CREATE_BY,
    )
    db.add(pca)
    db.commit()
    db.refresh(pca)
    return pca


def _make_quality(db: Session, pca: PCArdlOntology, name: str, uri: str) -> PCArdlQuality:
    quality = PCArdlQuality(
        pca_rdl_id=pca.pca_rdl_id, pca_rdl_quality_name=name,
        pca_rdl_quality_uri=uri, create_by=CREATE_BY,
    )
    db.add(quality)
    db.commit()
    db.refresh(quality)
    return quality


def _make_potential(db: Session, pca: PCArdlOntology, name: str, uri: str) -> PCArdlPotential:
    potential = PCArdlPotential(
        pca_rdl_id=pca.pca_rdl_id, pca_rdl_potential_name=name,
        pca_rdl_potential_uri=uri, create_by=CREATE_BY,
    )
    db.add(potential)
    db.commit()
    db.refresh(potential)
    return potential


def _map_quality(db: Session, quality: PCArdlQuality, company: Company, name: str, **overrides):
    mapping = CompanyMappingQuality(
        pca_rdl_quality_id=quality.pca_rdl_quality_id, company_id=company.company_id,
        company_mapping_quality_name=name, create_by=CREATE_BY, **overrides,
    )
    db.add(mapping)
    db.commit()
    return mapping


def _map_potential(db: Session, potential: PCArdlPotential, company: Company, name: str, **overrides):
    mapping = CompanyMappingPotential(
        pca_rdl_potential_id=potential.pca_rdl_potential_id, company_id=company.company_id,
        company_mapping_potential_name=name, create_by=CREATE_BY, **overrides,
    )
    db.add(mapping)
    db.commit()
    return mapping


class TestCompareCompanies:
    """ComparisonService.compare_companies"""

    def test_compare_two_companies_quality(self, test_db: Session):
        company_a = _make_company(test_db, "Company A")
        company_b = _make_company(test_db, "Company B")
        pca = _make_pca_class(test_db, "Centrifugal Pump", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_1")
        quality = _make_quality(test_db, pca, "pressure", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_2")
        _map_quality(test_db, quality, company_a, "CompanyAPressure", company_mapping_quality_uri="http://a.example.org/pressure")
        _map_quality(test_db, quality, company_b, "CompanyBPressure", company_mapping_quality_uri="http://b.example.org/pressure")

        result = ComparisonService.compare_companies(
            test_db, [company_a.company_id, company_b.company_id], "quality"
        )

        assert {c["company_id"] for c in result["companies"]} == {company_a.company_id, company_b.company_id}
        assert len(result["comparison"]) == 1
        class_entry = result["comparison"][0]
        assert class_entry["pca_rdl_class"] == "Centrifugal Pump"
        assert class_entry["potential"] == []
        quality_entry = class_entry["quality"][0]
        by_company = {c["company_id"]: c for c in quality_entry["companies"]}
        assert by_company[company_a.company_id]["mapped_name"] == "CompanyAPressure"
        assert by_company[company_b.company_id]["mapped_name"] == "CompanyBPressure"

    def test_compare_two_companies_activity(self, test_db: Session):
        company_a = _make_company(test_db, "Company A")
        company_b = _make_company(test_db, "Company B")
        pca = _make_pca_class(test_db, "Centrifugal Pump", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_1")
        potential = _make_potential(test_db, pca, "Pumping", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_3")
        _map_potential(test_db, potential, company_a, "CompanyAPumping", company_mapping_potential_return_type="xsd:boolean")
        _map_potential(test_db, potential, company_b, "CompanyBPumping", company_mapping_potential_return_type="xsd:boolean")

        result = ComparisonService.compare_companies(
            test_db, [company_a.company_id, company_b.company_id], "potential"
        )

        class_entry = result["comparison"][0]
        assert class_entry["quality"] == []
        potential_entry = class_entry["potential"][0]
        by_company = {c["company_id"]: c for c in potential_entry["companies"]}
        assert by_company[company_a.company_id]["mapped_name"] == "CompanyAPumping"
        assert by_company[company_a.company_id]["return_type"] == "xsd:boolean"
        assert by_company[company_b.company_id]["mapped_name"] == "CompanyBPumping"

    def test_compare_three_companies(self, test_db: Session):
        companies = [_make_company(test_db, f"Company {i}") for i in range(3)]
        pca = _make_pca_class(test_db, "Centrifugal Pump", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_1")
        quality = _make_quality(test_db, pca, "pressure", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_2")
        for i, company in enumerate(companies):
            _map_quality(test_db, quality, company, f"Pressure{i}")

        result = ComparisonService.compare_companies(
            test_db, [c.company_id for c in companies], "quality"
        )

        assert len(result["companies"]) == 3
        quality_entry = result["comparison"][0]["quality"][0]
        assert {c["company_id"] for c in quality_entry["companies"]} == {c.company_id for c in companies}

    def test_compare_single_company(self, test_db: Session):
        company_a = _make_company(test_db, "Company A")
        pca = _make_pca_class(test_db, "Centrifugal Pump", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_1")
        quality = _make_quality(test_db, pca, "pressure", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_2")
        _map_quality(test_db, quality, company_a, "CompanyAPressure")

        result = ComparisonService.compare_companies(test_db, [company_a.company_id], "quality")

        assert len(result["companies"]) == 1
        quality_entry = result["comparison"][0]["quality"][0]
        assert len(quality_entry["companies"]) == 1
        assert quality_entry["companies"][0]["mapped_name"] == "CompanyAPressure"

    def test_compare_no_common_classes(self, test_db: Session):
        """Companies mapped to entirely different PCA classes: every property row shows
        exactly one real company mapping and 'N/A' placeholders for the rest."""
        company_a = _make_company(test_db, "Company A")
        company_b = _make_company(test_db, "Company B")
        pca_pump = _make_pca_class(test_db, "Centrifugal Pump", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_1")
        pca_valve = _make_pca_class(test_db, "Valve", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_9")
        quality_pump = _make_quality(test_db, pca_pump, "pressure", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_2")
        quality_valve = _make_quality(test_db, pca_valve, "flow rate", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_5")
        _map_quality(test_db, quality_pump, company_a, "CompanyAPressure")
        _map_quality(test_db, quality_valve, company_b, "CompanyBFlowRate")

        result = ComparisonService.compare_companies(
            test_db, [company_a.company_id, company_b.company_id], "quality"
        )

        assert len(result["comparison"]) == 2
        for class_entry in result["comparison"]:
            mapped_names = {c["company_id"]: c["mapped_name"] for c in class_entry["quality"][0]["companies"]}
            na_count = sum(1 for name in mapped_names.values() if name == "N/A")
            assert na_count == 1

    def test_compare_companies_not_found(self, test_db: Session):
        """Non-existent company IDs don't raise — they just fall back to the raw ID as the name."""
        fake_ids = [str(uuid.uuid4()), str(uuid.uuid4())]

        result = ComparisonService.compare_companies(test_db, fake_ids, "quality")

        assert result["comparison"] == []
        assert [c["company_name"] for c in result["companies"]] == fake_ids


class TestComparisonExport:
    """ComparisonService.get_comparison_export"""

    def test_export_csv_format(self, test_db: Session):
        company_a = _make_company(test_db, "Company A")
        pca = _make_pca_class(test_db, "Centrifugal Pump", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_1")
        quality = _make_quality(test_db, pca, "pressure", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_2")
        _map_quality(test_db, quality, company_a, "CompanyAPressure")

        csv_text = ComparisonService.get_comparison_export(test_db, [company_a.company_id])
        reader = csv.reader(io.StringIO(csv_text))
        rows = list(reader)

        assert rows[0] == [
            "pca_rdl_class", "property_type", "pca_property_name", "pca_property_uri",
            "company_name", "internal_name", "internal_uri", "data_type", "unit_or_return_type",
        ]
        assert "," in csv_text.splitlines()[0]

    def test_export_csv_content(self, test_db: Session):
        company_a = _make_company(test_db, "Company A")
        pca = _make_pca_class(test_db, "Centrifugal Pump", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_1")
        quality = _make_quality(test_db, pca, "pressure", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_2")
        potential = _make_potential(test_db, pca, "Pumping", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_3")
        _map_quality(
            test_db, quality, company_a, "CompanyAPressure",
            company_mapping_quality_uri="http://a.example.org/pressure",
            company_mapping_quality_data_type="xsd:float",
            company_mapping_quality_unit_type="bar",
        )
        _map_potential(
            test_db, potential, company_a, "CompanyAPumping",
            company_mapping_potential_return_type="xsd:boolean",
        )

        csv_text = ComparisonService.get_comparison_export(test_db, [company_a.company_id])
        rows = list(csv.reader(io.StringIO(csv_text)))

        assert len(rows) == 3  # header + 1 quality row + 1 potential row
        quality_row = next(r for r in rows if r[1] == "quality")
        assert quality_row == [
            "Centrifugal Pump", "quality", "pressure", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_2",
            "Company A", "CompanyAPressure", "http://a.example.org/pressure", "xsd:float", "bar",
        ]
        potential_row = next(r for r in rows if r[1] == "potential")
        assert potential_row == [
            "Centrifugal Pump", "potential", "Pumping", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_3",
            "Company A", "CompanyAPumping", "", "", "xsd:boolean",
        ]
