"""Tests for the four-layer document validation pipeline on ValidationService.

    1. Completeness                 validate_completeness
    2. IRI Syntax                   validate_iri_format
    3. Term Existence               verify_uris
    4. Class–Property Applicability validate_domain_range

The per-row inline helpers (validate_uri_format, validate_row_completeness,
validate_mapping_row, validate_inline_mappings) are covered in
test_validation_service.py.
"""
import pytest
from unittest.mock import AsyncMock, patch

from app.services.validation_service import ValidationService
from app.services.ontology_service import OntologyService
from app.api.routes.validation import QualityRow, ActivityRow, SectionData

PUMP_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100004064"
PRESSURE_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003596"
PUMPING_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100000011"
FAKE_UOM_URI = "http://example.org/fake/uom"
INTERNAL_PRESSURE_URI = "http://company.example.org/pressure"
INTERNAL_PUMPING_URI = "http://company.example.org/pumping"


def _quality(id="q1", **overrides) -> QualityRow:
    row = {
        "id": id, "pcaName": "pressure", "pcaUri": PRESSURE_URI,
        "internalName": "CompanyPressure", "internalUri": INTERNAL_PRESSURE_URI,
        "internalUnit": "bar", "dataType": "xsd:float", "uom": "",
    }
    row.update(overrides)
    return QualityRow(**row)


def _activity(id="a1", **overrides) -> ActivityRow:
    row = {
        "id": id, "pcaName": "Pumping", "pcaUri": PUMPING_URI,
        "internalName": "CompanyPumping", "internalUri": INTERNAL_PUMPING_URI,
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
    """ValidationService.validate_completeness (Layer 1: Completeness)"""

    def test_fully_mapped_quality_no_violations(self):
        sections = [_section(qualities=[_quality()])]
        violations = ValidationService.validate_completeness(sections)
        assert violations == []

    def test_missing_internal_name_warning(self):
        sections = [_section(qualities=[_quality(internalName="")])]
        violations = ValidationService.validate_completeness(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "internalName"
        assert violations[0]["severity"] == "warning"

    def test_missing_internal_uri_warning(self):
        sections = [_section(qualities=[_quality(internalUri="")])]
        violations = ValidationService.validate_completeness(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "internalUri"

    def test_missing_internal_unit_warning(self):
        sections = [_section(qualities=[_quality(internalUnit="")])]
        violations = ValidationService.validate_completeness(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "internalUnit"

    def test_missing_data_type_warning(self):
        sections = [_section(qualities=[_quality(dataType="")])]
        violations = ValidationService.validate_completeness(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "dataType"

    def test_unmapped_quality_single_warning(self):
        """No internalName AND no valid internalUri -> a single 'no internal mapping'
        warning instead of four separate per-field warnings."""
        sections = [_section(qualities=[_quality(internalName="", internalUri="", internalUnit="", dataType="")])]
        violations = ValidationService.validate_completeness(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "row"

    def test_activity_missing_return_type_warning(self):
        sections = [_section(activities=[_activity(returnType="")])]
        violations = ValidationService.validate_completeness(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "returnType"
        assert violations[0]["row_type"] == "activity"

    def test_activity_missing_internal_name_warning(self):
        """internalName empty but internalUri valid -> still counted as mapped,
        so the per-field 'no internal name' warning fires."""
        sections = [_section(activities=[_activity(internalName="")])]
        violations = ValidationService.validate_completeness(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "internalName"
        assert violations[0]["row_type"] == "activity"

    def test_activity_missing_internal_uri_warning(self):
        """internalUri empty but internalName present -> still mapped,
        so the per-field 'no internal URI' warning fires."""
        sections = [_section(activities=[_activity(internalUri="")])]
        violations = ValidationService.validate_completeness(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "internalUri"
        assert violations[0]["row_type"] == "activity"

    def test_unmapped_activity_single_warning(self):
        sections = [_section(activities=[_activity(internalName="", internalUri="", returnType="")])]
        violations = ValidationService.validate_completeness(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "row"

    def test_empty_sections_no_violations(self):
        sections = [_section(qualities=[], activities=[])]
        violations = ValidationService.validate_completeness(sections)
        assert violations == []



class TestValidateIriFormat:
    """ValidationService.validate_iri_format (Layer 2: IRI Syntax)"""

    def test_valid_iri_no_violations(self):
        sections = [_section(qualities=[_quality()], activities=[_activity()])]
        violations = ValidationService.validate_iri_format(sections)
        assert violations == []

    def test_invalid_internal_uri_detected(self):
        sections = [_section(qualities=[_quality(internalUri="not a uri")])]
        violations = ValidationService.validate_iri_format(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "internalUri"
        assert violations[0]["row_type"] == "quality"

    def test_invalid_pca_uri_detected(self):
        sections = [_section(qualities=[_quality(pcaUri="broken")])]
        violations = ValidationService.validate_iri_format(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "pcaUri"

    def test_invalid_uom_detected(self):
        sections = [_section(qualities=[_quality(uom="bad uom")])]
        violations = ValidationService.validate_iri_format(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "uom"

    def test_dash_uom_skipped(self):
        """'-' is a sentinel meaning 'no unit of measure' — not a malformed URI."""
        sections = [_section(qualities=[_quality(uom="-")])]
        violations = ValidationService.validate_iri_format(sections)
        assert violations == []

    def test_multiple_invalid_fields_same_row(self):
        sections = [_section(qualities=[_quality(internalUri="broken", pcaUri="also broken")])]
        violations = ValidationService.validate_iri_format(sections)
        assert len(violations) == 2
        assert {v["field"] for v in violations} == {"internalUri", "pcaUri"}

    def test_activity_invalid_iri_detected(self):
        sections = [_section(activities=[_activity(internalUri="not a uri")])]
        violations = ValidationService.validate_iri_format(sections)
        assert len(violations) == 1
        assert violations[0]["field"] == "internalUri"
        assert violations[0]["row_type"] == "activity"

    def test_activity_empty_pca_uri_skipped(self):
        """An empty pcaUri on an activity is skipped, not flagged as malformed —
        same 'nothing to check yet' treatment as an empty quality field."""
        sections = [_section(activities=[_activity(pcaUri="")])]
        violations = ValidationService.validate_iri_format(sections)
        assert violations == []



class TestVerifyUris:
    """ValidationService.verify_uris (Layer 3: Term Existence)"""

    @pytest.mark.asyncio
    async def test_all_uris_found_no_violations(self):
        sections = [_section(qualities=[_quality()], activities=[_activity()])]
        mock_verify = AsyncMock(return_value={
            PUMP_URI: True, PRESSURE_URI: True, PUMPING_URI: True,
            INTERNAL_PRESSURE_URI: True, INTERNAL_PUMPING_URI: True,
        })
        with patch.object(OntologyService, "verify_uris", new=mock_verify):
            violations, available = await ValidationService.verify_uris(sections)

        assert violations == []
        assert available is True
        # class, pcaUri x2 and internalUri x2 are all sent in one batch
        assert set(mock_verify.call_args.args[0]) == {
            PUMP_URI, PRESSURE_URI, PUMPING_URI, INTERNAL_PRESSURE_URI, INTERNAL_PUMPING_URI,
        }

    @pytest.mark.asyncio
    async def test_unknown_internal_uri_quality_error(self):
        """internalUri is checked with the same severity as the PCA-side URIs."""
        sections = [_section(qualities=[_quality()])]
        with patch.object(OntologyService, "verify_uris", new=AsyncMock(return_value={
            PUMP_URI: True, PRESSURE_URI: True, INTERNAL_PRESSURE_URI: False,
        })):
            violations, available = await ValidationService.verify_uris(sections)

        assert available is True
        assert len(violations) == 1
        assert violations[0]["field"] == "internalUri"
        assert violations[0]["row_type"] == "quality"
        assert violations[0]["severity"] == "error"
        assert violations[0]["uri"] == INTERNAL_PRESSURE_URI

    @pytest.mark.asyncio
    async def test_unknown_internal_uri_activity_error(self):
        sections = [_section(activities=[_activity()])]
        with patch.object(OntologyService, "verify_uris", new=AsyncMock(return_value={
            PUMP_URI: True, PUMPING_URI: True, INTERNAL_PUMPING_URI: False,
        })):
            violations, available = await ValidationService.verify_uris(sections)

        assert len(violations) == 1
        assert violations[0]["field"] == "internalUri"
        assert violations[0]["row_type"] == "activity"
        assert violations[0]["severity"] == "error"

    @pytest.mark.asyncio
    async def test_empty_internal_uri_not_sent(self):
        """An unmapped row (empty internalUri) is Layer 1's concern, not Layer 3's."""
        sections = [_section(qualities=[_quality(internalUri="")])]
        mock_verify = AsyncMock(return_value={PUMP_URI: True, PRESSURE_URI: True})
        with patch.object(OntologyService, "verify_uris", new=mock_verify):
            violations, _ = await ValidationService.verify_uris(sections)

        assert "" not in mock_verify.call_args.args[0]
        assert violations == []

    @pytest.mark.asyncio
    async def test_class_uri_from_editor_shape_is_checked(self):
        """The editor sends pcaClass as {classUri, classLabel}; the request model
        normalises it so the class URI reaches the knowledge-graph check."""
        section = SectionData(
            id="s1",
            pcaClass={"classUri": "http://example.org/fake/class", "classLabel": "Ghost"},
            qualities=[], activities=[],
        )
        with patch.object(OntologyService, "verify_uris", new=AsyncMock(return_value={
            "http://example.org/fake/class": False,
        })):
            violations, _ = await ValidationService.verify_uris([section])

        assert len(violations) == 1
        assert violations[0]["row_type"] == "section"
        assert violations[0]["name"] == "Ghost"

    @pytest.mark.asyncio
    async def test_unknown_pca_uri_error(self):
        sections = [_section(qualities=[_quality()])]
        with patch.object(OntologyService, "verify_uris", new=AsyncMock(return_value={
            PUMP_URI: True, PRESSURE_URI: False,
        })):
            violations, available = await ValidationService.verify_uris(sections)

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
            violations, available = await ValidationService.verify_uris(sections)

        assert available is True
        uom_violations = [v for v in violations if v["field"] == "uom"]
        assert len(uom_violations) == 1
        assert uom_violations[0]["severity"] == "error"

    @pytest.mark.asyncio
    async def test_malformed_uri_skipped(self):
        """A malformed URI is Layer 2 (IRI Syntax)'s job — Layer 3 must not send
        it to SPARQL, whether it is a pcaUri or an internalUri."""
        sections = [_section(
            qualities=[_quality(pcaUri="not a uri", internalUri="also not a uri")],
            activities=[],
        )]
        mock_verify = AsyncMock(return_value={PUMP_URI: True})
        with patch.object(OntologyService, "verify_uris", new=mock_verify):
            await ValidationService.verify_uris(sections)

        called_uris = mock_verify.call_args.args[0]
        assert "not a uri" not in called_uris
        assert "also not a uri" not in called_uris

    @pytest.mark.asyncio
    async def test_uri_verification_graphdb_unavailable(self):
        sections = [_section(qualities=[_quality()])]
        with patch.object(OntologyService, "verify_uris", new=AsyncMock(side_effect=Exception("GraphDB down"))):
            violations, available = await ValidationService.verify_uris(sections)

        assert violations == []
        assert available is False


class TestValidateDomainRange:
    """ValidationService.validate_domain_range (Layer 4: Class–Property Applicability)"""

    @pytest.mark.asyncio
    async def test_applicable_quality_no_violation(self):
        sections = [_section(qualities=[_quality()])]
        applicability = {
            "valid_qualities": {(PUMP_URI, PRESSURE_URI), (PUMP_URI, INTERNAL_PRESSURE_URI)},
            "valid_activities": set(),
        }
        mock_check = AsyncMock(return_value=applicability)
        with patch.object(OntologyService, "check_class_property_applicability", new=mock_check):
            violations, available = await ValidationService.validate_domain_range(sections)

        assert violations == []
        assert available is True
        # both the PCA property and the company property are paired with the class
        assert set(mock_check.call_args.args[0]) == {
            (PUMP_URI, PRESSURE_URI), (PUMP_URI, INTERNAL_PRESSURE_URI),
        }

    @pytest.mark.asyncio
    async def test_inapplicable_quality_violation(self):
        sections = [_section(qualities=[_quality()])]
        applicability = {"valid_qualities": {(PUMP_URI, INTERNAL_PRESSURE_URI)}, "valid_activities": set()}
        with patch.object(OntologyService, "check_class_property_applicability", new=AsyncMock(return_value=applicability)):
            violations, available = await ValidationService.validate_domain_range(sections)

        assert available is True
        assert len(violations) == 1
        assert violations[0]["severity"] == "warning"
        assert violations[0]["row_type"] == "quality"
        assert violations[0]["field"] == "pcaUri"

    @pytest.mark.asyncio
    async def test_inapplicable_internal_uri_quality_warning(self):
        """The PCA property is applicable but the company property has no
        restriction on the class -> one warning on the internalUri field."""
        sections = [_section(qualities=[_quality()])]
        applicability = {"valid_qualities": {(PUMP_URI, PRESSURE_URI)}, "valid_activities": set()}
        with patch.object(OntologyService, "check_class_property_applicability", new=AsyncMock(return_value=applicability)):
            violations, available = await ValidationService.validate_domain_range(sections)

        assert len(violations) == 1
        assert violations[0]["severity"] == "warning"
        assert violations[0]["field"] == "internalUri"
        assert violations[0]["uri"] == INTERNAL_PRESSURE_URI
        assert INTERNAL_PRESSURE_URI in violations[0]["message"]

    @pytest.mark.asyncio
    async def test_applicable_activity_no_violation(self):
        sections = [_section(activities=[_activity()])]
        applicability = {
            "valid_qualities": set(),
            "valid_activities": {(PUMP_URI, PUMPING_URI), (PUMP_URI, INTERNAL_PUMPING_URI)},
        }
        with patch.object(OntologyService, "check_class_property_applicability", new=AsyncMock(return_value=applicability)):
            violations, available = await ValidationService.validate_domain_range(sections)

        assert violations == []
        assert available is True

    @pytest.mark.asyncio
    async def test_inapplicable_activity_violation(self):
        sections = [_section(activities=[_activity()])]
        applicability = {"valid_qualities": set(), "valid_activities": set()}
        with patch.object(OntologyService, "check_class_property_applicability", new=AsyncMock(return_value=applicability)):
            violations, available = await ValidationService.validate_domain_range(sections)

        assert available is True
        assert {(v["field"], v["severity"], v["row_type"]) for v in violations} == {
            ("pcaUri", "warning", "activity"), ("internalUri", "warning", "activity"),
        }

    @pytest.mark.asyncio
    async def test_malformed_internal_uri_not_paired(self):
        sections = [_section(qualities=[_quality(internalUri="not a uri")])]
        applicability = {"valid_qualities": {(PUMP_URI, PRESSURE_URI)}, "valid_activities": set()}
        mock_check = AsyncMock(return_value=applicability)
        with patch.object(OntologyService, "check_class_property_applicability", new=mock_check):
            violations, _ = await ValidationService.validate_domain_range(sections)

        assert mock_check.call_args.args[0] == [(PUMP_URI, PRESSURE_URI)]
        assert violations == []

    @pytest.mark.asyncio
    async def test_editor_class_shape_is_checked(self):
        """pcaClass as {classUri, classLabel} (the editor's shape) must not skip the section."""
        section = SectionData(
            id="s1",
            pcaClass={"classUri": PUMP_URI, "classLabel": "Centrifugal Pump"},
            qualities=[_quality()], activities=[],
        )
        applicability = {"valid_qualities": {(PUMP_URI, INTERNAL_PRESSURE_URI)}, "valid_activities": set()}
        mock_check = AsyncMock(return_value=applicability)
        with patch.object(OntologyService, "check_class_property_applicability", new=mock_check):
            violations, _ = await ValidationService.validate_domain_range([section])

        assert mock_check.called
        assert len(violations) == 1
        assert "Centrifugal Pump" in violations[0]["message"]

    @pytest.mark.asyncio
    async def test_section_without_pca_uri_skipped(self):
        """A section whose pcaClass has no pcaUri is skipped entirely —
        no GraphDB call is made and no violations are produced."""
        sections = [_section(qualities=[_quality()], class_uri=None)]

        violations, available = await ValidationService.validate_domain_range(sections)

        assert violations == []
        assert available is True

    @pytest.mark.asyncio
    async def test_domain_range_graphdb_unavailable(self):
        sections = [_section(qualities=[_quality()])]
        with patch.object(OntologyService, "check_class_property_applicability", new=AsyncMock(side_effect=Exception("GraphDB down"))):
            violations, available = await ValidationService.validate_domain_range(sections)

        assert violations == []
        assert available is False
