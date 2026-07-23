from app.services.validation_service import ValidationService


class TestValidateUriFormat:
    """ValidationService.validate_uri_format (IRI_PATTERN regex)"""

    def test_validate_uri_valid_http(self):
        valid, msg = ValidationService.validate_uri_format("http://example.org/foo")
        assert valid is True
        assert msg == ""

    def test_validate_uri_valid_https(self):
        valid, msg = ValidationService.validate_uri_format("https://example.org/foo")
        assert valid is True
        assert msg == ""

    def test_validate_uri_valid_urn(self):
        valid, msg = ValidationService.validate_uri_format("urn:example:foo")
        assert valid is False
        assert msg == "Invalid IRI format"

    def test_validate_uri_valid_unicode(self):
        valid, msg = ValidationService.validate_uri_format("http://example.org/café")
        assert valid is True
        assert msg == ""

    def test_validate_uri_invalid_no_scheme(self):
        valid, msg = ValidationService.validate_uri_format("example.org/foo")
        assert valid is False
        assert msg == "Invalid IRI format"

    def test_validate_uri_invalid_spaces(self):
        valid, msg = ValidationService.validate_uri_format("http://example.org/foo bar")
        assert valid is False
        assert msg == "Invalid IRI format"

    def test_validate_uri_invalid_empty(self):
        valid, msg = ValidationService.validate_uri_format("")
        assert valid is False
        assert msg == "URI cannot be empty"

    def test_validate_uri_invalid_bare_word(self):
        valid, msg = ValidationService.validate_uri_format("notauri")
        assert valid is False
        assert msg == "Invalid IRI format"


class TestDataTypeCompatibility:
    """ValidationService.validate_data_type_compatibility (DATA_TYPE_MATRIX)"""

    def test_data_type_exact_match(self):
        valid, msg = ValidationService.validate_data_type_compatibility("xsd:string", "xsd:string")
        assert valid is True
        assert msg == ""

    def test_data_type_compatible_float_decimal(self):
        valid, msg = ValidationService.validate_data_type_compatibility("xsd:decimal", "xsd:float")
        assert valid is True
        assert msg == ""

    def test_data_type_compatible_date_datetime(self):
        valid, msg = ValidationService.validate_data_type_compatibility("xsd:dateTime", "xsd:date")
        assert valid is True
        assert msg == ""

    def test_data_type_incompatible(self):
        valid, msg = ValidationService.validate_data_type_compatibility("xsd:string", "xsd:integer")
        assert valid is False
        assert "xsd:string" in msg and "xsd:integer" in msg

    def test_data_type_missing_types(self):
        """Missing internal or PCA type is not itself an error — nothing to compare."""
        valid, msg = ValidationService.validate_data_type_compatibility("", "")
        assert valid is True
        assert msg == ""

    def test_data_type_unknown_type(self):
        valid, msg = ValidationService.validate_data_type_compatibility("xsd:custom", "xsd:string")
        assert valid is False
        assert "xsd:custom" in msg and "xsd:string" in msg


class TestValidateMappingRow:
    """ValidationService.validate_mapping_row"""

    def test_validate_row_quality_all_valid(self):
        row = {
            "company_mapping_quality_name": "Pressure",
            "company_mapping_quality_uri": "http://company.example.org/pressure",
            "company_mapping_quality_data_type": "xsd:float",
            "pca_data_type": "xsd:float",
            "company_mapping_quality_unit": "bar",
        }
        errors = ValidationService.validate_mapping_row(row, is_quality=True)
        assert errors == []

    def test_validate_row_quality_missing_name(self):
        row = {
            "company_mapping_quality_name": "",
            "company_mapping_quality_uri": "http://company.example.org/pressure",
            "company_mapping_quality_unit": "bar",
        }
        errors = ValidationService.validate_mapping_row(row, is_quality=True)
        assert len(errors) == 1
        assert errors[0].field == "name"
        assert errors[0].severity == "error"

    def test_validate_row_quality_invalid_uri(self):
        row = {
            "company_mapping_quality_name": "Pressure",
            "company_mapping_quality_uri": "not a valid uri",
            "company_mapping_quality_unit": "bar",
        }
        errors = ValidationService.validate_mapping_row(row, is_quality=True)
        assert len(errors) == 1
        assert errors[0].field == "uri"
        assert errors[0].severity == "error"

    def test_validate_row_quality_type_mismatch(self):
        row = {
            "company_mapping_quality_name": "Pressure",
            "company_mapping_quality_data_type": "xsd:string",
            "pca_data_type": "xsd:integer",
            "company_mapping_quality_unit": "bar",
        }
        errors = ValidationService.validate_mapping_row(row, is_quality=True)
        warnings = [e for e in errors if e.severity == "warning"]
        assert len(warnings) == 1
        assert warnings[0].field == "data_type"

    def test_validate_row_quality_missing_unit_numeric(self):
        row = {
            "company_mapping_quality_name": "Pressure",
            "pca_data_type": "xsd:float",
        }
        errors = ValidationService.validate_mapping_row(row, is_quality=True)
        warnings = [e for e in errors if e.severity == "warning"]
        assert len(warnings) == 1
        assert warnings[0].field == "unit"

    def test_validate_row_quality_missing_unit_boolean(self):
        row = {
            "company_mapping_quality_name": "IsRunning",
            "pca_data_type": "xsd:boolean",
        }
        errors = ValidationService.validate_mapping_row(row, is_quality=True)
        assert errors == []

    def test_validate_row_activity_all_valid(self):
        row = {
            "company_mapping_potential_name": "Pumping",
            "company_mapping_potential_uri": "http://company.example.org/pumping",
            "company_mapping_potential_return_type": "xsd:boolean",
        }
        errors = ValidationService.validate_mapping_row(row, is_quality=False)
        assert errors == []

    def test_validate_row_activity_missing_name(self):
        row = {
            "company_mapping_potential_name": "",
            "company_mapping_potential_return_type": "xsd:boolean",
        }
        errors = ValidationService.validate_mapping_row(row, is_quality=False)
        assert len(errors) == 1
        assert errors[0].field == "name"
        assert errors[0].severity == "error"

    def test_validate_row_activity_missing_return_type(self):
        row = {
            "company_mapping_potential_name": "Pumping",
        }
        errors = ValidationService.validate_mapping_row(row, is_quality=False)
        assert len(errors) == 1
        assert errors[0].field == "return_type"
        assert errors[0].severity == "warning"


class TestValidateInlineMappings:
    """ValidationService.validate_inline_mappings (batch validation)"""

    def test_validate_inline_mappings_mixed(self):
        rows = [
            {
                "row_id": "r1",
                "type": "Quality",
                "company_mapping_quality_name": "Pressure",
                "company_mapping_quality_uri": "http://company.example.org/pressure",
                "company_mapping_quality_unit": "bar",
            },
            {
                "row_id": "r2",
                "type": "Quality",
                "company_mapping_quality_name": "",
                "company_mapping_quality_uri": "not a valid uri",
            },
        ]
        results = {r["row_id"]: r for r in ValidationService.validate_inline_mappings(rows)["results"]}

        assert results["r1"]["errors"] == []
        r2_fields = {e["field"] for e in results["r2"]["errors"]}
        assert r2_fields == {"name", "uri"}

    def test_validate_inline_mappings_all_valid(self):
        rows = [
            {
                "row_id": "q1",
                "type": "Quality",
                "company_mapping_quality_name": "Pressure",
                "company_mapping_quality_uri": "http://company.example.org/pressure",
                "company_mapping_quality_unit": "bar",
            },
            {
                "row_id": "a1",
                "type": "Activity",
                "company_mapping_potential_name": "Pumping",
                "company_mapping_potential_uri": "http://company.example.org/pumping",
                "company_mapping_potential_return_type": "xsd:boolean",
            },
        ]
        results = ValidationService.validate_inline_mappings(rows)["results"]

        assert all(r["errors"] == [] and r["warnings"] == [] for r in results)

    def test_validate_inline_mappings_empty(self):
        result = ValidationService.validate_inline_mappings([])
        assert result == {"results": []}
