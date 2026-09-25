import csv
import io
import uuid

from sqlalchemy.orm import Session

from app.services.comparison_service import ComparisonService
from app.models.models import (
    Company, Document, DocumentHistory, PCArdlOntology, PCArdlQuality, PCArdlPotential,
    CompanyMappingQuality, CompanyMappingPotential,
)

CREATE_BY = "test-user"


def _make_company(db: Session, name: str) -> Company:
    company = Company(company_name=name, status="active")
    db.add(company)
    db.commit()
    db.refresh(company)
    return company


def _make_document_version(db: Session, company: Company) -> DocumentHistory:
    document = Document(
        company_id=company.company_id,
        document_name=f"Doc {uuid.uuid4().hex[:6]}",
        create_by=CREATE_BY,
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    history = DocumentHistory(
        document_id=document.document_id,
        company_id=company.company_id,
        document_version="1.0",
        create_by=CREATE_BY,
    )
    db.add(history)
    db.commit()
    db.refresh(history)
    return history


def _make_pca_class(db: Session, history: DocumentHistory, class_name: str, class_uri: str) -> PCArdlOntology:
    pca = PCArdlOntology(
        document_history_id=history.document_history_id,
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


class TestGetMyClasses:
    """ComparisonService.get_my_classes — used by the route handler that used
    to run this query inline."""

    def test_returns_classes_grouped_with_versions(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        history = _make_document_version(test_db, company)
        _make_pca_class(test_db, history, "Centrifugal Pump", "http://x/Pump")

        result = ComparisonService.get_my_classes(test_db, company.company_id)

        assert len(result) == 1
        assert result[0]["class_uri"] == "http://x/Pump"
        assert len(result[0]["versions"]) == 1
        assert result[0]["versions"][0]["version"] == "1.0"

    def test_groups_multiple_versions_of_the_same_class_uri(self, test_db: Session):
        """The same class_uri appearing across multiple document versions is
        grouped under one entry with multiple version records, not duplicated."""
        company = _make_company(test_db, "Company A")
        history1 = _make_document_version(test_db, company)
        _make_pca_class(test_db, history1, "Centrifugal Pump", "http://x/Pump")
        history2 = _make_document_version(test_db, company)
        _make_pca_class(test_db, history2, "Centrifugal Pump", "http://x/Pump")

        result = ComparisonService.get_my_classes(test_db, company.company_id)

        assert len(result) == 1
        assert result[0]["class_uri"] == "http://x/Pump"
        assert len(result[0]["versions"]) == 2

    def test_returns_empty_list_for_company_with_no_classes(self, test_db: Session):
        company = _make_company(test_db, "Empty Co")

        result = ComparisonService.get_my_classes(test_db, company.company_id)

        assert result == []


class TestGetClassVersions:
    """ComparisonService.get_class_versions"""

    def test_returns_versions_for_matching_class_and_company(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        history = _make_document_version(test_db, company)
        _make_pca_class(test_db, history, "Centrifugal Pump", "http://x/Pump")

        result = ComparisonService.get_class_versions(test_db, "http://x/Pump", company.company_id)

        assert len(result) == 1
        assert result[0]["version"] == "1.0"

    def test_returns_empty_list_when_class_not_present(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        _make_document_version(test_db, company)

        result = ComparisonService.get_class_versions(test_db, "http://x/DoesNotExist", company.company_id)

        assert result == []


class TestGetVersionClassData:
    """ComparisonService.get_version_class_data"""

    def test_history_not_found_returns_empty_result(self, test_db: Session):
        result = ComparisonService.get_version_class_data(test_db, "does-not-exist", "http://x/Pump")

        assert result == {"qualities": [], "activities": [], "found": False}

    def test_ontology_not_found_returns_empty_result(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        history = _make_document_version(test_db, company)

        result = ComparisonService.get_version_class_data(test_db, history.document_history_id, "http://x/DoesNotExist")

        assert result == {"qualities": [], "activities": [], "found": False}

    def test_found_returns_qualities_and_activities_with_mappings(self, test_db: Session):
        company = _make_company(test_db, "Company A")
        history = _make_document_version(test_db, company)
        pca = _make_pca_class(test_db, history, "Centrifugal Pump", "http://x/Pump")
        quality = _make_quality(test_db, pca, "pressure", "http://x/Pressure")
        potential = _make_potential(test_db, pca, "Start", "http://x/Start")
        _map_quality(
            test_db, quality, company, "InternalPressure",
            company_mapping_quality_uri="http://internal/Pressure",
            company_mapping_quality_data_type="xsd:float",
            company_mapping_quality_unit_type="bar",
        )
        _map_potential(
            test_db, potential, company, "InternalStart",
            company_mapping_potential_return_type="bool",
        )

        result = ComparisonService.get_version_class_data(test_db, history.document_history_id, "http://x/Pump")

        assert result["found"] is True
        assert len(result["qualities"]) == 1
        assert result["qualities"][0]["internal_name"] == "InternalPressure"
        assert len(result["activities"]) == 1
        assert result["activities"][0]["internal_name"] == "InternalStart"


class TestComparisonExport:
    """ComparisonService.get_comparison_export — grouped by class, matched by PCA
    property URI across companies, mirroring the Cross-Company Comparison screen."""

    def test_export_single_company_quality_and_activity(self, test_db: Session):
        company_a = _make_company(test_db, "Company A")
        history = _make_document_version(test_db, company_a)
        pca = _make_pca_class(test_db, history, "Centrifugal Pump", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_1")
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

        items = [{"version_id": history.document_history_id, "class_uri": pca.pca_rdl_class_uri}]
        csv_text = ComparisonService.get_comparison_export(test_db, items)
        rows = list(csv.reader(io.StringIO(csv_text)))

        # Every row in the file is padded to the widest row's column count (6,
        # from the Quality Properties section) so spreadsheet apps parse the
        # whole file as one consistent table instead of misreading short title
        # rows as plain text.
        assert rows[0] == ["Class: Centrifugal Pump", "", "", "", "", ""]
        assert rows[1] == ["Quality Properties", "", "", "", "", ""]
        assert rows[2] == [
            "PCA Name", "PCA URI",
            "Company A - Internal Name", "Company A - Internal URI", "Company A - Data Type", "Company A - Unit",
        ]
        assert rows[3] == [
            "pressure", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_2",
            "CompanyAPressure", "http://a.example.org/pressure", "xsd:float", "bar",
        ]
        assert rows[4] == ["Activities", "", "", "", "", ""]
        assert rows[5] == [
            "PCA Name", "PCA URI",
            "Company A - Internal Name", "Company A - Internal URI", "Company A - Return Type", "",
        ]
        assert rows[6] == [
            "Pumping", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_3", "CompanyAPumping", "", "xsd:boolean", "",
        ]
        assert rows[7] == ["", "", "", "", "", ""]  # blank separator row after the class block

    def test_export_groups_multiple_companies_side_by_side_and_marks_unmatched_as_na(self, test_db: Session):
        company_a = _make_company(test_db, "Company A")
        company_b = _make_company(test_db, "Company B")
        history_a = _make_document_version(test_db, company_a)
        history_b = _make_document_version(test_db, company_b)

        # Same class_uri, but each company's own PCArdlOntology/quality rows —
        # company A only has "acceleration", company B only has "density".
        pca_a = _make_pca_class(test_db, history_a, "Centrifugal Pump", "http://x/Pump")
        accel_a = _make_quality(test_db, pca_a, "acceleration", "http://x/accel")
        _map_quality(test_db, accel_a, company_a, "AccelA", company_mapping_quality_uri="http://a.example/accel")

        pca_b = _make_pca_class(test_db, history_b, "Centrifugal Pump", "http://x/Pump")
        density_b = _make_quality(test_db, pca_b, "density", "http://x/density")
        _map_quality(test_db, density_b, company_b, "DensityB", company_mapping_quality_uri="http://b.example/density")

        items = [
            {"version_id": history_a.document_history_id, "class_uri": "http://x/Pump"},
            {"version_id": history_b.document_history_id, "class_uri": "http://x/Pump"},
        ]
        csv_text = ComparisonService.get_comparison_export(test_db, items)
        rows = list(csv.reader(io.StringIO(csv_text)))

        assert rows[0] == ["Class: Centrifugal Pump"] + [""] * 9
        assert rows[1] == ["Quality Properties"] + [""] * 9
        assert rows[2] == [
            "PCA Name", "PCA URI",
            "Company A - Internal Name", "Company A - Internal URI", "Company A - Data Type", "Company A - Unit",
            "Company B - Internal Name", "Company B - Internal URI", "Company B - Data Type", "Company B - Unit",
        ]
        # "acceleration" only exists on Company A's version of the class — Company B is N/A.
        accel_row = next(r for r in rows if r[0] == "acceleration")
        assert accel_row == [
            "acceleration", "http://x/accel", "AccelA", "http://a.example/accel", "", "",
            "N/A", "N/A", "N/A", "N/A",
        ]
        # "density" only exists on Company B's version of the class — Company A is N/A.
        density_row = next(r for r in rows if r[0] == "density")
        assert density_row == [
            "density", "http://x/density", "N/A", "N/A", "N/A", "N/A",
            "DensityB", "http://b.example/density", "", "",
        ]
        # No activities were seeded, so the Activities section is omitted entirely.
        assert "Activities" not in [r[0] if r else None for r in rows]

    def test_export_shared_property_across_companies_appears_once(self, test_db: Session):
        """Two companies mapping the SAME PCA property (shared uri) must produce
        a single row, not a duplicate — the second company's occurrence of that
        uri is deduplicated via the `seen` set."""
        company_a = _make_company(test_db, "Company A")
        company_b = _make_company(test_db, "Company B")
        history_a = _make_document_version(test_db, company_a)
        history_b = _make_document_version(test_db, company_b)

        pca_a = _make_pca_class(test_db, history_a, "Centrifugal Pump", "http://x/Pump")
        pressure_a = _make_quality(test_db, pca_a, "pressure", "http://x/pressure")
        _map_quality(test_db, pressure_a, company_a, "PressA", company_mapping_quality_uri="http://a.example/pressure")

        pca_b = _make_pca_class(test_db, history_b, "Centrifugal Pump", "http://x/Pump")
        pressure_b = _make_quality(test_db, pca_b, "pressure", "http://x/pressure")
        _map_quality(test_db, pressure_b, company_b, "PressB", company_mapping_quality_uri="http://b.example/pressure")

        items = [
            {"version_id": history_a.document_history_id, "class_uri": "http://x/Pump"},
            {"version_id": history_b.document_history_id, "class_uri": "http://x/Pump"},
        ]
        csv_text = ComparisonService.get_comparison_export(test_db, items)
        rows = list(csv.reader(io.StringIO(csv_text)))

        pressure_rows = [r for r in rows if r and r[0] == "pressure"]
        assert len(pressure_rows) == 1
        assert pressure_rows[0] == [
            "pressure", "http://x/pressure",
            "PressA", "http://a.example/pressure", "", "",
            "PressB", "http://b.example/pressure", "", "",
        ]

    def test_export_skips_items_with_unknown_version_or_class(self, test_db: Session):
        company_a = _make_company(test_db, "Company A")
        history = _make_document_version(test_db, company_a)

        items = [
            {"version_id": "does-not-exist", "class_uri": "http://x/1"},
            {"version_id": history.document_history_id, "class_uri": "http://not-mapped/1"},
        ]
        csv_text = ComparisonService.get_comparison_export(test_db, items)

        assert csv_text == ""  # every item was invalid — nothing to export

    def test_export_skips_item_with_mismatched_company_or_document_id(self, test_db: Session):
        company_a = _make_company(test_db, "Company A")
        history = _make_document_version(test_db, company_a)
        pca = _make_pca_class(test_db, history, "Centrifugal Pump", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_1")
        quality = _make_quality(test_db, pca, "pressure", "http://rds.posccaesar.org/ontology/plm/rdl/PCA_2")
        _map_quality(test_db, quality, company_a, "CompanyAPressure")

        # Mismatched company_id (covers line 44-45)
        items_company = [{
            "company_id": "some-other-company",
            "document_id": history.document_id,
            "version_id": history.document_history_id,
            "class_uri": pca.pca_rdl_class_uri,
        }]
        assert ComparisonService.get_comparison_export(test_db, items_company) == ""

        # Mismatched document_id (covers line 46-47)
        items_doc = [{
            "company_id": company_a.company_id,
            "document_id": "some-other-document",
            "version_id": history.document_history_id,
            "class_uri": pca.pca_rdl_class_uri,
        }]
        assert ComparisonService.get_comparison_export(test_db, items_doc) == ""

    def test_export_skips_item_missing_version_or_class_uri(self, test_db: Session):
        # Covers line 36-37
        items = [
            {"version_id": None, "class_uri": "http://x/1"},
            {"version_id": "v-1", "class_uri": None},
        ]
        assert ComparisonService.get_comparison_export(test_db, items) == ""
