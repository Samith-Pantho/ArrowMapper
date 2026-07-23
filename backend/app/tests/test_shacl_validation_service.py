import pytest
from unittest.mock import AsyncMock, patch

from app.services.shacl_validation_service import ShaclValidationService
from app.services.ontology_service import OntologyService
from app.api.routes.validation import QualityRow, ActivityRow, SectionData

PUMP_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100004064"
PRESSURE_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003596"
PUMPING_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100000011"
FAKE_UOM_URI = "http://example.org/fake/uom"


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


class TestValidateCompleteness:
    """ShaclValidationService.validate_completeness (Layer 1)"""

    def test_fully_mapped_quality_no_violations(self):
        sections = [_section(qualities=[_quality()])]
        violations = ShaclValidationService.validate_completeness(sections)
        assert violations == []

    def test_missing_internal_name_warning(self):
        sections = [_section(qualities=[_quality(internalName="")])]
        violations = ShaclValidationService.validate_completeness(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "internalName"
        assert violations[0]["severity"] == "warning"

    def test_missing_internal_uri_warning(self):
        sections = [_section(qualities=[_quality(internalUri="")])]
        violations = ShaclValidationService.validate_completeness(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "internalUri"

    def test_missing_internal_unit_warning(self):
        sections = [_section(qualities=[_quality(internalUnit="")])]
        violations = ShaclValidationService.validate_completeness(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "internalUnit"

    def test_missing_data_type_warning(self):
        sections = [_section(qualities=[_quality(dataType="")])]
        violations = ShaclValidationService.validate_completeness(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "dataType"

    def test_unmapped_quality_single_warning(self):
        """No internalName AND no valid internalUri -> a single 'no internal mapping'
        warning instead of four separate per-field warnings."""
        sections = [_section(qualities=[_quality(internalName="", internalUri="", internalUnit="", dataType="")])]
        violations = ShaclValidationService.validate_completeness(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "row"

    def test_activity_missing_return_type_warning(self):
        sections = [_section(activities=[_activity(returnType="")])]
        violations = ShaclValidationService.validate_completeness(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "returnType"
        assert violations[0]["row_type"] == "activity"

    def test_activity_missing_internal_name_warning(self):
        """internalName empty but internalUri valid -> still counted as mapped,
        so the per-field 'no internal name' warning fires."""
        sections = [_section(activities=[_activity(internalName="")])]
        violations = ShaclValidationService.validate_completeness(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "internalName"
        assert violations[0]["row_type"] == "activity"

    def test_activity_missing_internal_uri_warning(self):
        """internalUri empty but internalName present -> still mapped,
        so the per-field 'no internal URI' warning fires."""
        sections = [_section(activities=[_activity(internalUri="")])]
        violations = ShaclValidationService.validate_completeness(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "internalUri"
        assert violations[0]["row_type"] == "activity"

    def test_unmapped_activity_single_warning(self):
        sections = [_section(activities=[_activity(internalName="", internalUri="", returnType="")])]
        violations = ShaclValidationService.validate_completeness(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "row"

    def test_empty_sections_no_violations(self):
        sections = [_section(qualities=[], activities=[])]
        violations = ShaclValidationService.validate_completeness(sections)
        assert violations == []


class TestVerifyUris:
    """ShaclValidationService.verify_uris (Layer 3)"""

    @pytest.mark.asyncio
    async def test_all_uris_found_no_violations(self):
        sections = [_section(qualities=[_quality()], activities=[_activity()])]
        with patch.object(OntologyService, "verify_uris", new=AsyncMock(return_value={
            PUMP_URI: True, PRESSURE_URI: True, PUMPING_URI: True,
        })):
            violations, available = await ShaclValidationService.verify_uris(sections)

        assert violations == []
        assert available is True

    @pytest.mark.asyncio
    async def test_unknown_pca_uri_error(self):
        sections = [_section(qualities=[_quality()])]
        with patch.object(OntologyService, "verify_uris", new=AsyncMock(return_value={
            PUMP_URI: True, PRESSURE_URI: False,
        })):
            violations, available = await ShaclValidationService.verify_uris(sections)

        assert available is True
        pca_violations = [v for v in violations if v["field"] == "pcaUri" and v["row_type"] == "quality"]
        assert len(pca_violations) == 1
        assert pca_violations[0]["severity"] == "error"

    @pytest.mark.asyncio
    async def test_unknown_uom_uri_error(self):
        sections = [_section(qualities=[_quality(uom=FAKE_UOM_URI)])]
        with patch.object(OntologyService, "verify_uris", new=AsyncMock(return_value={
            PUMP_URI: True, PRESSURE_URI: True, FAKE_UOM_URI: False,
        })):
            violations, available = await ShaclValidationService.verify_uris(sections)

        assert available is True
        uom_violations = [v for v in violations if v["field"] == "uom"]
        assert len(uom_violations) == 1
        assert uom_violations[0]["severity"] == "error"

    @pytest.mark.asyncio
    async def test_malformed_uri_skipped(self):
        """A malformed pcaUri is Layer 2's job — Layer 3 must not send it to SPARQL."""
        sections = [_section(qualities=[_quality(pcaUri="not a uri")], activities=[])]
        mock_verify = AsyncMock(return_value={PUMP_URI: True})
        with patch.object(OntologyService, "verify_uris", new=mock_verify):
            await ShaclValidationService.verify_uris(sections)

        called_uris = mock_verify.call_args.args[0]
        assert "not a uri" not in called_uris

    @pytest.mark.asyncio
    async def test_uri_verification_graphdb_unavailable(self):
        sections = [_section(qualities=[_quality()])]
        with patch.object(OntologyService, "verify_uris", new=AsyncMock(side_effect=Exception("GraphDB down"))):
            violations, available = await ShaclValidationService.verify_uris(sections)

        assert violations == []
        assert available is False
