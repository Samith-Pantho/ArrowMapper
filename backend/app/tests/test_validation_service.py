import pytest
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
        # ipath-rootless (RFC 3987): urn:, tel:, mailto:, doi: have no
        # leading "/" after the scheme. Previously rejected.
        valid, msg = ValidationService.validate_uri_format("urn:example:foo")
        assert valid is True
        assert msg == ""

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


class TestValidateCompleteness:
    """ValidationService.validate_row_completeness"""

    def test_completeness_quality_all_present(self):
        row = {
            "company_mapping_quality_uri": "http://company.example.org/pressure",
            "company_mapping_quality_data_type": "xsd:float",
            "company_mapping_quality_unit": "bar",
        }
        assert ValidationService.validate_row_completeness(row, is_quality=True) == []

    def test_completeness_quality_missing_uri(self):
        row = {
            "company_mapping_quality_data_type": "xsd:float",
            "company_mapping_quality_unit": "bar",
        }
        warnings = ValidationService.validate_row_completeness(row, is_quality=True)
        assert [w.field for w in warnings] == ["uri"]
        assert warnings[0].severity == "warning"

    def test_completeness_quality_missing_data_type(self):
        row = {
            "company_mapping_quality_uri": "http://company.example.org/pressure",
            "company_mapping_quality_unit": "bar",
        }
        warnings = ValidationService.validate_row_completeness(row, is_quality=True)
        assert [w.field for w in warnings] == ["data_type"]

    def test_completeness_quality_missing_unit(self):
        row = {
            "company_mapping_quality_uri": "http://company.example.org/pressure",
            "company_mapping_quality_data_type": "xsd:float",
        }
        warnings = ValidationService.validate_row_completeness(row, is_quality=True)
        assert [w.field for w in warnings] == ["unit"]

    def test_completeness_quality_all_missing(self):
        warnings = ValidationService.validate_row_completeness({}, is_quality=True)
        assert {w.field for w in warnings} == {"uri", "data_type", "unit"}

    def test_completeness_activity_all_present(self):
        row = {
            "company_mapping_potential_uri": "http://company.example.org/pumping",
            "company_mapping_potential_return_type": "xsd:boolean",
        }
        assert ValidationService.validate_row_completeness(row, is_quality=False) == []

    def test_completeness_activity_missing_uri(self):
        row = {"company_mapping_potential_return_type": "xsd:boolean"}
        warnings = ValidationService.validate_row_completeness(row, is_quality=False)
        assert [w.field for w in warnings] == ["uri"]

    def test_completeness_activity_missing_return_type(self):
        row = {"company_mapping_potential_uri": "http://company.example.org/pumping"}
        warnings = ValidationService.validate_row_completeness(row, is_quality=False)
        assert [w.field for w in warnings] == ["return_type"]


class TestValidateMappingRow:
    """ValidationService.validate_mapping_row"""

    def test_validate_row_quality_all_valid(self):
        row = {
            "company_mapping_quality_name": "Pressure",
            "company_mapping_quality_uri": "http://company.example.org/pressure",
            "company_mapping_quality_data_type": "xsd:float",
            "company_mapping_quality_unit": "bar",
        }
        errors = ValidationService.validate_mapping_row(row, is_quality=True)
        assert errors == []

    def test_validate_row_quality_missing_name(self):
        row = {
            "company_mapping_quality_name": "",
            "company_mapping_quality_uri": "http://company.example.org/pressure",
            "company_mapping_quality_data_type": "xsd:float",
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
            "company_mapping_quality_data_type": "xsd:float",
            "company_mapping_quality_unit": "bar",
        }
        errors = ValidationService.validate_mapping_row(row, is_quality=True)
        assert len(errors) == 1
        assert errors[0].field == "uri"
        assert errors[0].severity == "error"

    def test_validate_row_quality_missing_uri(self):
        row = {
            "company_mapping_quality_name": "Pressure",
            "company_mapping_quality_data_type": "xsd:float",
            "company_mapping_quality_unit": "bar",
        }
        errors = ValidationService.validate_mapping_row(row, is_quality=True)
        assert len(errors) == 1
        assert errors[0].field == "uri"
        assert errors[0].severity == "warning"

    def test_validate_row_quality_missing_data_type(self):
        row = {
            "company_mapping_quality_name": "Pressure",
            "company_mapping_quality_uri": "http://company.example.org/pressure",
            "company_mapping_quality_unit": "bar",
        }
        errors = ValidationService.validate_mapping_row(row, is_quality=True)
        assert len(errors) == 1
        assert errors[0].field == "data_type"
        assert errors[0].severity == "warning"

    def test_validate_row_quality_missing_unit(self):
        row = {
            "company_mapping_quality_name": "Pressure",
            "company_mapping_quality_uri": "http://company.example.org/pressure",
            "company_mapping_quality_data_type": "xsd:float",
        }
        errors = ValidationService.validate_mapping_row(row, is_quality=True)
        assert len(errors) == 1
        assert errors[0].field == "unit"
        assert errors[0].severity == "warning"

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
            "company_mapping_potential_uri": "http://company.example.org/pumping",
            "company_mapping_potential_return_type": "xsd:boolean",
        }
        errors = ValidationService.validate_mapping_row(row, is_quality=False)
        assert len(errors) == 1
        assert errors[0].field == "name"
        assert errors[0].severity == "error"

    def test_validate_row_activity_missing_uri(self):
        row = {
            "company_mapping_potential_name": "Pumping",
            "company_mapping_potential_return_type": "xsd:boolean",
        }
        errors = ValidationService.validate_mapping_row(row, is_quality=False)
        assert len(errors) == 1
        assert errors[0].field == "uri"
        assert errors[0].severity == "warning"

    def test_validate_row_activity_missing_return_type(self):
        row = {
            "company_mapping_potential_name": "Pumping",
            "company_mapping_potential_uri": "http://company.example.org/pumping",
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
                "company_mapping_quality_data_type": "xsd:float",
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
                "company_mapping_quality_data_type": "xsd:float",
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

    def test_validate_inline_mappings_missing_type(self):
        rows = [{"row_id": "r1", "company_mapping_quality_name": "Pressure"}]
        results = ValidationService.validate_inline_mappings(rows)["results"]

        assert results[0]["row_id"] == "r1"
        assert [e["field"] for e in results[0]["errors"]] == ["type"]
        assert results[0]["warnings"] == []

    def test_validate_inline_mappings_unknown_type(self):
        rows = [{"row_id": "r1", "type": "quality", "company_mapping_quality_name": "Pressure"}]
        results = ValidationService.validate_inline_mappings(rows)["results"]

        assert [e["field"] for e in results[0]["errors"]] == ["type"]


class TestIriGrammarConformance:
    """RFC 3987 grammar conformance, production by production.

    Each test names the ABNF production it exercises, so a reader can check
    the pattern against the RFC rather than against a list of examples.
    """

    # --- ipath-rootless: scheme ":" segment, no leading "/" -------------
    @pytest.mark.parametrize("iri", [
        "urn:isbn:0451450523",
        "urn:oasis:names:specification:docbook:dtd:xml:4.1.2",
        "tel:+358-40-1234567",
        "mailto:engineer@example.org",
        "doi:10.1000/182",
    ])
    def test_ipath_rootless_accepted(self, iri):
        assert ValidationService.validate_uri_format(iri)[0] is True

    # --- pct-encoded = "%" HEXDIG HEXDIG -------------------------------
    @pytest.mark.parametrize("iri,expected", [
        ("http://example.org/a%20b", True),
        ("http://example.org/%zz", False),
        ("http://example.org/%g1", False),
        ("http://example.org/%2", False),
    ])
    def test_pct_encoded(self, iri, expected):
        assert ValidationService.validate_uri_format(iri)[0] is expected

    # --- ifragment excludes "#" ----------------------------------------
    def test_single_fragment_accepted(self):
        assert ValidationService.validate_uri_format(
            "http://example.org/x#frag")[0] is True

    def test_repeated_fragment_delimiter_rejected(self):
        assert ValidationService.validate_uri_format(
            "http://example.org/x#frag#frag2")[0] is False

    # --- iprivate belongs to iquery only, never to ipath ----------------
    def test_iprivate_allowed_in_query(self):
        assert ValidationService.validate_uri_format(
            "http://example.org/p?q=\ue001")[0] is True

    def test_iprivate_rejected_in_path(self):
        assert ValidationService.validate_uri_format(
            "http://example.org/\ue001")[0] is False

    # --- ihost: IP-literal / IPv4address / ireg-name --------------------
    @pytest.mark.parametrize("iri", [
        "http://192.0.2.16:80/",
        "http://[2001:db8::1]:8080/p",
        "ldap://[2001:db8::7]/c=GB?objectClass?one",
        "http://user:pw@example.org/x",
    ])
    def test_ihost_forms_accepted(self, iri):
        assert ValidationService.validate_uri_format(iri)[0] is True

    def test_empty_ireg_name_accepted(self):
        # ireg-name = *( ... ) permits zero characters, so an empty host is
        # valid generic IRI syntax (cf. file:///etc/hosts). Whether an empty
        # host is legal for a particular scheme is a scheme rule (RFC 7230
        # for http), not part of RFC 3987, and is out of this layer's scope.
        assert ValidationService.validate_uri_format("http:///a")[0] is True

    # --- ucschar (RFC 3987 Section 2.2) ---------------------------------
    def test_ucschar_accepted_in_path(self):
        assert ValidationService.validate_uri_format(
            "http://example.org/\u00e9t\u00e9")[0] is True

    # --- scheme = ALPHA *( ALPHA / DIGIT / "+" / "-" / "." ) ------------
    @pytest.mark.parametrize("iri", [
        "1http://example.org",   # scheme must start with ALPHA
        "://example.org",        # no scheme
        "example.org/foo",       # no scheme
    ])
    def test_scheme_required(self, iri):
        assert ValidationService.validate_uri_format(iri)[0] is False

    # --- the IRIs the system actually handles ---------------------------
    @pytest.mark.parametrize("iri", [
        "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100004064",
        "http://rds.posccaesar.org/ontology/plm/ont/core",
        "http://standards.iso.org/iso/15926/part14/ont/core#hasQuality",
        "http://www.w3.org/2000/01/rdf-schema#subClassOf",
        "http://www.ontology-of-units-of-measure.org/resource/om-2/symbol",
    ])
    def test_ontology_iris_accepted(self, iri):
        assert ValidationService.validate_uri_format(iri)[0] is True
