import pytest
from unittest.mock import AsyncMock, patch

from app.services.owl_validation_service import OwlValidationService
from app.services.ontology_service import OntologyService
from app.api.routes.validation import QualityRow, ActivityRow, SectionData

PUMP_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100004064"
PRESSURE_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003596"
PUMPING_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100000011"


def _quality(id="q1", **overrides) -> QualityRow:
    row = {
        "id": id, "pcaName": "pressure", "pcaUri": PRESSURE_URI,
        "internalName": "CompanyPressure", "internalUri": "http://company.example.org/pressure",
        "internalUnit": "bar", "dataType": "xsd:float", "uom": "",
    }
    row.update(overrides)
    return QualityRow(**row)


def _activity(id="a1", **overrides) -> ActivityRow:
    row = {
        "id": id, "pcaName": "Pumping", "pcaUri": PUMPING_URI,
        "internalName": "CompanyPumping", "internalUri": "http://company.example.org/pumping",
        "returnType": "xsd:boolean",
    }
    row.update(overrides)
    return ActivityRow(**row)


def _section(qualities=None, activities=None, class_uri=PUMP_URI, class_name="Centrifugal Pump") -> SectionData:
    return SectionData(
        id="s1",
        pcaClass={"pcaUri": class_uri, "pcaName": class_name},
        qualities=qualities or [],
        activities=activities or [],
    )


class TestValidateIriFormat:
    """OwlValidationService.validate_iri_format (Layer 2)"""

    def test_valid_iri_no_violations(self):
        sections = [_section(qualities=[_quality()], activities=[_activity()])]
        violations = OwlValidationService.validate_iri_format(sections)
        assert violations == []

    def test_invalid_internal_uri_detected(self):
        sections = [_section(qualities=[_quality(internalUri="not a uri")])]
        violations = OwlValidationService.validate_iri_format(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "internalUri"
        assert violations[0]["row_type"] == "quality"

    def test_invalid_pca_uri_detected(self):
        sections = [_section(qualities=[_quality(pcaUri="broken")])]
        violations = OwlValidationService.validate_iri_format(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "pcaUri"

    def test_invalid_uom_detected(self):
        sections = [_section(qualities=[_quality(uom="bad uom")])]
        violations = OwlValidationService.validate_iri_format(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "uom"

    def test_dash_uom_skipped(self):
        """'-' is a sentinel meaning 'no unit of measure' — not a malformed URI."""
        sections = [_section(qualities=[_quality(uom="-")])]
        violations = OwlValidationService.validate_iri_format(sections)
        assert violations == []

    def test_multiple_invalid_fields_same_row(self):
        sections = [_section(qualities=[_quality(internalUri="broken", pcaUri="also broken")])]
        violations = OwlValidationService.validate_iri_format(sections)
        assert len(violations) == 2
        assert {v["field"] for v in violations} == {"internalUri", "pcaUri"}

    def test_activity_invalid_iri_detected(self):
        sections = [_section(activities=[_activity(internalUri="not a uri")])]
        violations = OwlValidationService.validate_iri_format(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "internalUri"
        assert violations[0]["row_type"] == "activity"


class TestValidateDomainRange:
    """OwlValidationService.validate_domain_range (Layer 4)"""

    @pytest.mark.asyncio
    async def test_applicable_quality_no_violation(self):
        sections = [_section(qualities=[_quality()])]
        applicability = {"valid_qualities": {(PUMP_URI, PRESSURE_URI)}, "valid_activities": set()}
        with patch.object(OntologyService, "check_class_property_applicability", new=AsyncMock(return_value=applicability)):
            violations, available = await OwlValidationService.validate_domain_range(sections)

        assert violations == []
        assert available is True

    @pytest.mark.asyncio
    async def test_inapplicable_quality_violation(self):
        sections = [_section(qualities=[_quality()])]
        applicability = {"valid_qualities": set(), "valid_activities": set()}
        with patch.object(OntologyService, "check_class_property_applicability", new=AsyncMock(return_value=applicability)):
            violations, available = await OwlValidationService.validate_domain_range(sections)

        assert available is True
        assert len(violations) == 1
        assert violations[0]["severity"] == "warning"
        assert violations[0]["row_type"] == "quality"

    @pytest.mark.asyncio
    async def test_applicable_activity_no_violation(self):
        sections = [_section(activities=[_activity()])]
        applicability = {"valid_qualities": set(), "valid_activities": {(PUMP_URI, PUMPING_URI)}}
        with patch.object(OntologyService, "check_class_property_applicability", new=AsyncMock(return_value=applicability)):
            violations, available = await OwlValidationService.validate_domain_range(sections)

        assert violations == []
        assert available is True

    @pytest.mark.asyncio
    async def test_inapplicable_activity_violation(self):
        sections = [_section(activities=[_activity()])]
        applicability = {"valid_qualities": set(), "valid_activities": set()}
        with patch.object(OntologyService, "check_class_property_applicability", new=AsyncMock(return_value=applicability)):
            violations, available = await OwlValidationService.validate_domain_range(sections)

        assert available is True
        assert len(violations) == 1
        assert violations[0]["severity"] == "warning"
        assert violations[0]["row_type"] == "activity"

    @pytest.mark.asyncio
    async def test_section_without_pca_uri_skipped(self):
        """A section whose pcaClass has no pcaUri is skipped entirely —
        no GraphDB call is made and no violations are produced."""
        sections = [_section(qualities=[_quality()], class_uri=None)]

        violations, available = await OwlValidationService.validate_domain_range(sections)

        assert violations == []
        assert available is True

    @pytest.mark.asyncio
    async def test_domain_range_graphdb_unavailable(self):
        sections = [_section(qualities=[_quality()])]
        with patch.object(OntologyService, "check_class_property_applicability", new=AsyncMock(side_effect=Exception("GraphDB down"))):
            violations, available = await OwlValidationService.validate_domain_range(sections)

        assert violations == []
        assert available is False
