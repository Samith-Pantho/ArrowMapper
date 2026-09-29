import logging
import re
from typing import List, Dict, Any
from dataclasses import dataclass

from app.services.ontology_service import OntologyService

logger = logging.getLogger(__name__)


@dataclass
class ValidationError:
    field: str
    message: str
    severity: str = "error"


class ValidationService:
    """Service for data validation.

    Two entry points share this class:

    * Inline row validation (``validate_inline_mappings``), used by the
      document editor on blur/focus-out for a single row.
    * The four-layer document validation pipeline, invoked by
      ``POST /api/v1/validation/validate``:

        1. Completeness                 ``validate_completeness``
        2. IRI Syntax                   ``validate_iri_format``
        3. Term Existence               ``verify_uris``
        4. Class–Property Applicability ``validate_domain_range``

    The pipeline methods take the parsed ``SectionData`` list from the
    request model; they only rely on attribute access, so any object with
    the same attribute names works (the tests build ``SectionData`` directly).
    """
    
    # Unicode ranges from RFC 3987 Section 2.2
    #   ucschar: U+00A0–U+D7FF, U+F900–U+FDCF, U+FDF0–U+FFEF,
    #            U+10000–U+1FFFD, U+20000–U+2FFFD, U+30000–U+3FFFD,
    #            U+40000–U+4FFFD, U+50000–U+5FFFD, U+60000–U+6FFFD,
    #            U+70000–U+7FFFD, U+80000–U+8FFFD, U+90000–U+9FFFD,
    #            U+A0000–U+AFFFD, U+B0000–U+BFFFD, U+C0000–U+CFFFD,
    #            U+D0000–U+DFFFD, U+E1000–U+EFFFD
    #   iprivate (query only): U+E000–U+F8FF, U+F0000–U+FFFFD, U+100000–U+10FFFD

    _UCSCHAR = (
        '\u00A0-\uD7FF'
        '\uF900-\uFDCF'
        '\uFDF0-\uFFEF'
        '\U00010000-\U0001FFFD'
        '\U00020000-\U0002FFFD'
        '\U00030000-\U0003FFFD'
        '\U00040000-\U0004FFFD'
        '\U00050000-\U0005FFFD'
        '\U00060000-\U0006FFFD'
        '\U00070000-\U0007FFFD'
        '\U00080000-\U0008FFFD'
        '\U00090000-\U0009FFFD'
        '\U000A0000-\U000AFFFD'
        '\U000B0000-\U000BFFFD'
        '\U000C0000-\U000CFFFD'
        '\U000D0000-\U000DFFFD'
        '\U000E1000-\U000EFFFD'
    )

    _IPRIVATE = (
        '\uE000-\uF8FF'
        '\U000F0000-\U000FFFFD'
        '\U00100000-\U0010FFFD'
    )

    # iunreserved = ALPHA / DIGIT / "-" / "." / "_" / "~" / ucschar
    _IUNRESERVED = r'a-zA-Z0-9\-._~' + _UCSCHAR

    # ------------------------------------------------------------------
    # RFC 3987 IRI grammar, transcribed production by production.
    # Reference: RFC 3987 Section 2.2 (IRI), which extends RFC 3986 (URI).
    # The grammar is non-recursive, so it is a regular language and can be
    # expressed exactly as a regular expression.
    # ------------------------------------------------------------------

    # pct-encoded = "%" HEXDIG HEXDIG
    _PCT = r'%[0-9A-Fa-f]{2}'

    # sub-delims = "!" / "$" / "&" / "'" / "(" / ")" / "*" / "+" / "," / ";" / "="
    _SUB_DELIMS = r"!$&'()*+,;="

    # ipchar = iunreserved / pct-encoded / sub-delims / ":" / "@"
    _IPCHAR = f"(?:[{_IUNRESERVED}{_SUB_DELIMS}:@]|{_PCT})"

    # isegment    = *ipchar
    # isegment-nz = 1*ipchar
    _ISEGMENT = f"{_IPCHAR}*"
    _ISEGMENT_NZ = f"{_IPCHAR}+"

    # iquery    = *( ipchar / iprivate / "/" / "?" )     -- iprivate ONLY here
    # ifragment = *( ipchar / "/" / "?" )                -- no "#", no iprivate
    _IQUERY = f"(?:{_IPCHAR}|[{_IPRIVATE}/?])*"
    _IFRAGMENT = f"(?:{_IPCHAR}|[/?])*"

    # iuserinfo = *( iunreserved / pct-encoded / sub-delims / ":" )
    _IUSERINFO = f"(?:[{_IUNRESERVED}{_SUB_DELIMS}:]|{_PCT})*"

    # ireg-name = *( iunreserved / pct-encoded / sub-delims )
    _IREG_NAME = f"(?:[{_IUNRESERVED}{_SUB_DELIMS}]|{_PCT})*"

    # IPv4address = dec-octet "." dec-octet "." dec-octet "." dec-octet
    _DEC_OCTET = r'(?:25[0-5]|2[0-4][0-9]|1[0-9][0-9]|[1-9]?[0-9])'
    _IPV4 = f"{_DEC_OCTET}\\.{_DEC_OCTET}\\.{_DEC_OCTET}\\.{_DEC_OCTET}"

    # IPv6address, all nine alternatives of RFC 3986 Appendix A
    _H16 = r'[0-9A-Fa-f]{1,4}'
    _LS32 = f"(?:{_H16}:{_H16}|{_IPV4})"
    _IPV6 = (
        "(?:"
        f"(?:{_H16}:){{6}}{_LS32}"
        f"|::(?:{_H16}:){{5}}{_LS32}"
        f"|(?:{_H16})?::(?:{_H16}:){{4}}{_LS32}"
        f"|(?:(?:{_H16}:){{0,1}}{_H16})?::(?:{_H16}:){{3}}{_LS32}"
        f"|(?:(?:{_H16}:){{0,2}}{_H16})?::(?:{_H16}:){{2}}{_LS32}"
        f"|(?:(?:{_H16}:){{0,3}}{_H16})?::{_H16}:{_LS32}"
        f"|(?:(?:{_H16}:){{0,4}}{_H16})?::{_LS32}"
        f"|(?:(?:{_H16}:){{0,5}}{_H16})?::{_H16}"
        f"|(?:(?:{_H16}:){{0,6}}{_H16})?::"
        ")"
    )

    # IPvFuture  = "v" 1*HEXDIG "." 1*( unreserved / sub-delims / ":" )
    # IP-literal = "[" ( IPv6address / IPvFuture ) "]"
    _IPVFUTURE = f"v[0-9A-Fa-f]+\\.[{_IUNRESERVED}{_SUB_DELIMS}:]+"
    _IP_LITERAL = f"\\[(?:{_IPV6}|{_IPVFUTURE})\\]"

    # ihost      = IP-literal / IPv4address / ireg-name
    # iauthority = [ iuserinfo "@" ] ihost [ ":" port ]
    _IHOST = f"(?:{_IP_LITERAL}|{_IPV4}|{_IREG_NAME})"
    _IAUTHORITY = f"(?:{_IUSERINFO}@)?{_IHOST}(?::[0-9]*)?"

    # ipath-abempty  = *( "/" isegment )
    # ipath-absolute = "/" [ isegment-nz *( "/" isegment ) ]
    # ipath-rootless = isegment-nz *( "/" isegment )   -- urn:, tel:, mailto:, doi:
    # ipath-empty    = 0<ipchar>
    _IPATH_ABEMPTY = f"(?:/{_ISEGMENT})*"
    _IPATH_ABSOLUTE = f"/(?:{_ISEGMENT_NZ}(?:/{_ISEGMENT})*)?"
    _IPATH_ROOTLESS = f"{_ISEGMENT_NZ}(?:/{_ISEGMENT})*"

    # ihier-part = "//" iauthority ipath-abempty
    #            / ipath-absolute / ipath-rootless / ipath-empty
    _IHIER_PART = (
        f"(?://{_IAUTHORITY}{_IPATH_ABEMPTY}"
        f"|{_IPATH_ABSOLUTE}"
        f"|{_IPATH_ROOTLESS}"
        f"|)"
    )

    # scheme = ALPHA *( ALPHA / DIGIT / "+" / "-" / "." )   -- ASCII only
    _SCHEME = r'[a-zA-Z][a-zA-Z0-9+.\-]*'

    # IRI = scheme ":" ihier-part [ "?" iquery ] [ "#" ifragment ]
    IRI_PATTERN = re.compile(
        f"^{_SCHEME}:{_IHIER_PART}"
        f"(?:\\?{_IQUERY})?"
        f"(?:#{_IFRAGMENT})?$"
    )

    @staticmethod
    def validate_uri_format(uri: str) -> tuple[bool, str]:
        """Validate URI/IRI format."""
        if not uri:
            return False, "URI cannot be empty"

        if ValidationService.IRI_PATTERN.match(uri):
            return True, ""
        else:
            return False, "Invalid IRI format"

    @staticmethod
    def validate_row_completeness(row: Dict[str, Any], is_quality: bool = True) -> List[ValidationError]:
        """Flag fields that are expected on a single inline mapping row but left empty."""
        warnings = []

        uri_field = "company_mapping_quality_uri" if is_quality else "company_mapping_potential_uri"
        if not row.get(uri_field):
            warnings.append(ValidationError(field="uri", message="URI is required", severity="warning"))

        if is_quality:
            if not row.get("company_mapping_quality_data_type"):
                warnings.append(ValidationError(field="data_type", message="Data type is required", severity="warning"))
            if not row.get("company_mapping_quality_unit"):
                warnings.append(ValidationError(field="unit", message="Unit of measurement is required", severity="warning"))
        else:
            if not row.get("company_mapping_potential_return_type"):
                warnings.append(ValidationError(field="return_type", message="Return type is required", severity="warning"))

        return warnings

    @staticmethod
    def validate_mapping_row(row: Dict[str, Any], is_quality: bool = True) -> List[ValidationError]:
        """Validate a single mapping row."""
        errors = []

        # Check if row has at least mapping name
        mapping_name = row.get("company_mapping_quality_name" if is_quality else "company_mapping_potential_name")
        if not mapping_name:
            errors.append(ValidationError(
                field="name",
                message="Mapping name is required",
                severity="error"
            ))

        # Validate URI format if present
        mapping_uri = row.get("company_mapping_quality_uri" if is_quality else "company_mapping_potential_uri")
        if mapping_uri:
            valid, msg = ValidationService.validate_uri_format(mapping_uri)
            if not valid:
                errors.append(ValidationError(
                    field="uri",
                    message=msg,
                    severity="error"
                ))

        errors.extend(ValidationService.validate_row_completeness(row, is_quality))

        return errors
    
    @staticmethod
    def validate_inline_mappings(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Validate a batch of mapping rows, each expected to be type 'Quality' or 'Activity'."""
        results = []

        for row in rows:
            row_id = row.get("row_id")
            row_type = row.get("type")

            if row_type == "Quality":
                validation_errors = ValidationService.validate_mapping_row(row, is_quality=True)
            elif row_type == "Activity":
                validation_errors = ValidationService.validate_mapping_row(row, is_quality=False)
            else:
                validation_errors = [ValidationError(
                    field="type",
                    message="Row type must be 'Quality' or 'Activity'",
                    severity="error",
                )]

            results.append({
                "row_id": row_id,
                "errors": [e.__dict__ for e in validation_errors if e.severity == "error"],
                "warnings": [e.__dict__ for e in validation_errors if e.severity == "warning"]
            })

        return {"results": results}

    # ══════════════════════════════════════════════════════════════════
    # Document validation pipeline (POST /api/v1/validation/validate)
    # ══════════════════════════════════════════════════════════════════

    @staticmethod
    def _format_violations(violations: List[Dict]) -> List[Dict]:
        return [
            {
                "title": violation["message"],
                "description": (
                    f"{violation.get('name', '-')} · {violation.get('row_type', '-').capitalize()}"
                    + (f" · Field: {violation.get('field', '')}" if violation.get("field") else "")
                ),
                "section_id": violation.get("section_id"),
                "row_id": violation.get("row_id"),
                "row_type": violation.get("row_type"),
                "severity": violation.get("severity", "error"),
                "field": violation.get("field"),
                "uri": violation.get("uri"),
            }
            for violation in violations
        ]

    @staticmethod
    def _layer_status(violations: List[Dict]) -> str:
        if not violations:
            return "pass"
        return "warning" if all(v.get("severity") == "warning" for v in violations) else "error"

    @staticmethod
    async def validate_sections(sections) -> Dict[str, Any]:
        """Run the authoritative four-layer pipeline for validation and saving."""
        completeness_violations = ValidationService.validate_completeness(sections)
        iri_violations = ValidationService.validate_iri_format(sections)
        term_violations, term_available = await ValidationService.verify_uris(sections)

        applicability_available = term_available
        if applicability_available:
            applicability_violations, applicability_available = (
                await ValidationService.validate_domain_range(sections)
            )
        else:
            applicability_violations = []

        section_counts: Dict[str, Dict[str, int]] = {
            section.id: {"errorCount": 0, "warningCount": 0} for section in sections
        }
        for violation in (
            completeness_violations
            + iri_violations
            + term_violations
            + applicability_violations
        ):
            counts = section_counts.get(violation.get("section_id"))
            if counts is None:
                continue
            key = "warningCount" if violation.get("severity") == "warning" else "errorCount"
            counts[key] += 1

        completeness_status = ValidationService._layer_status(completeness_violations)
        iri_status = ValidationService._layer_status(iri_violations)
        term_status = ValidationService._layer_status(term_violations)
        applicability_status = ValidationService._layer_status(applicability_violations)
        degraded = not (term_available and applicability_available)
        overall_status = (
            "error"
            if iri_status == "error" or term_status == "error"
            else "incomplete"
            if degraded
            else "warning"
            if completeness_status != "pass" or applicability_status == "warning"
            else "pass"
        )

        return {
            "completeness": {
                "status": completeness_status,
                "violations": ValidationService._format_violations(completeness_violations),
            },
            "iri_syntax": {
                "status": iri_status,
                "violations": ValidationService._format_violations(iri_violations),
            },
            "term_existence": {
                "status": term_status if term_available else "unavailable",
                "violations": ValidationService._format_violations(term_violations),
                "available": term_available,
            },
            "applicability": {
                "status": applicability_status if applicability_available else "unavailable",
                "violations": ValidationService._format_violations(applicability_violations),
                "available": applicability_available,
            },
            "sections": [
                {
                    "section_id": section_id,
                    "errorCount": counts["errorCount"],
                    "warningCount": counts["warningCount"],
                }
                for section_id, counts in section_counts.items()
            ],
            "overall_status": overall_status,
        }

    # ── Layer 1: Completeness ─────────────────────────────────────────

    @staticmethod
    def validate_completeness(sections) -> List[Dict]:
        """
        Check that mapped rows have all required fields populated.

        Quality checks:  internalName, internalUri, internalUnit, dataType
        Activity checks: internalName, internalUri, returnType
        Unmapped rows (no internalName and no valid internalUri) get a
        single 'no internal mapping' warning instead of per-field warnings.
        """
        violations: List[Dict] = []

        for section in sections:
            # ── Qualities ──
            for q in section.qualities:
                is_mapped = bool(
                    q.internalName
                    or ValidationService.validate_uri_format(q.internalUri)[0]
                )
                if is_mapped:
                    if not q.internalName:
                        violations.append({
                            "section_id": section.id, "row_id": q.id,
                            "row_type": "quality", "severity": "warning",
                            "name": q.pcaName,
                            "message": f"Quality '{q.pcaName}' has no internal name mapped",
                            "field": "internalName",
                        })
                    if not q.internalUri:
                        violations.append({
                            "section_id": section.id, "row_id": q.id,
                            "row_type": "quality", "severity": "warning",
                            "name": q.pcaName,
                            "message": f"Quality '{q.pcaName}' has no internal URI mapped",
                            "field": "internalUri",
                        })
                    if not q.internalUnit:
                        violations.append({
                            "section_id": section.id, "row_id": q.id,
                            "row_type": "quality", "severity": "warning",
                            "name": q.pcaName,
                            "message": f"Quality '{q.pcaName}' has no internal unit mapped",
                            "field": "internalUnit",
                        })
                    if not q.dataType:
                        violations.append({
                            "section_id": section.id, "row_id": q.id,
                            "row_type": "quality", "severity": "warning",
                            "name": q.pcaName,
                            "message": f"Quality '{q.pcaName}' has no data type mapped",
                            "field": "dataType",
                        })
                else:
                    violations.append({
                        "section_id": section.id, "row_id": q.id,
                        "row_type": "quality", "severity": "warning",
                        "name": q.pcaName,
                        "message": f"Quality '{q.pcaName}' has no internal mapping",
                        "field": "row",
                    })

            # ── Activities ──
            for a in section.activities:
                is_mapped = bool(
                    a.internalName
                    or ValidationService.validate_uri_format(a.internalUri)[0]
                )
                if is_mapped:
                    if not a.internalName:
                        violations.append({
                            "section_id": section.id, "row_id": a.id,
                            "row_type": "activity", "severity": "warning",
                            "name": a.pcaName,
                            "message": f"Activity '{a.pcaName}' has no internal name mapped",
                            "field": "internalName",
                        })
                    if not a.internalUri:
                        violations.append({
                            "section_id": section.id, "row_id": a.id,
                            "row_type": "activity", "severity": "warning",
                            "name": a.pcaName,
                            "message": f"Activity '{a.pcaName}' has no internal URI mapped",
                            "field": "internalUri",
                        })
                    if not a.returnType:
                        violations.append({
                            "section_id": section.id, "row_id": a.id,
                            "row_type": "activity", "severity": "warning",
                            "name": a.pcaName,
                            "message": f"Activity '{a.pcaName}' has no return type mapped",
                            "field": "returnType",
                        })
                else:
                    violations.append({
                        "section_id": section.id, "row_id": a.id,
                        "row_type": "activity", "severity": "warning",
                        "name": a.pcaName,
                        "message": f"Activity '{a.pcaName}' has no internal mapping",
                        "field": "row",
                    })

        return violations

    # ── Layer 2: IRI Syntax ───────────────────────────────────────────

    @staticmethod
    def validate_iri_format(sections) -> List[Dict]:
        """
        Check that every URI field on quality and activity rows conforms
        to the IRI specification (RFC 3987).

        Quality fields checked: internalUri, pcaUri, uom
        Activity fields checked: internalUri, pcaUri
        """
        violations: List[Dict] = []

        for section in sections:
            for q in section.qualities:
                for field, uri in [
                    ("internalUri", q.internalUri),
                    ("pcaUri", q.pcaUri),
                    ("uom", q.uom),
                ]:
                    if uri and uri != "-":
                        valid, msg = ValidationService.validate_uri_format(uri)
                        if not valid:
                            violations.append({
                                "section_id": section.id,
                                "row_id": q.id,
                                "row_type": "quality",
                                "severity": "error",
                                "name": q.pcaName,
                                "message": f"Invalid IRI for '{q.pcaName}': {msg}",
                                "field": field,
                            })

            for a in section.activities:
                for field, uri in [
                    ("internalUri", a.internalUri),
                    ("pcaUri", a.pcaUri),
                ]:
                    if uri and uri != "-":
                        valid, msg = ValidationService.validate_uri_format(uri)
                        if not valid:
                            violations.append({
                                "section_id": section.id,
                                "row_id": a.id,
                                "row_type": "activity",
                                "severity": "error",
                                "name": a.pcaName,
                                "message": f"Invalid IRI for '{a.pcaName}': {msg}",
                                "field": field,
                            })

        return violations

    # ── Layer 3: Term Existence ───────────────────────────────────────

    @staticmethod
    async def verify_uris(sections) -> tuple[List[Dict], bool]:
        """
        Verify that every URI in the document exists in the knowledge graph
        via SPARQL: the section class URI, ``pcaUri`` and ``uom`` on
        qualities, ``pcaUri`` on activities, and ``internalUri`` on both.

        Internal URIs resolve only when the company's own ontology has been
        loaded into a GraphDB named graph; until then every internal URI is
        reported as missing.

        Only URIs that passed the Layer 2 IRI Syntax check are sent —
        malformed ones are already flagged there and would break the SPARQL
        VALUES clause.

        Returns (violations, available).  ``available`` is False when
        GraphDB is unreachable.
        """
        uri_map: Dict[str, List[Dict]] = {}

        def _collect(uri, info):
            if uri and uri != "-" and ValidationService.validate_uri_format(uri)[0]:
                uri_map.setdefault(uri, []).append(info)

        for section in sections:
            if section.pcaClass and section.pcaClass.get("pcaUri"):
                _collect(section.pcaClass["pcaUri"], {
                    "section_id": section.id, "row_id": None,
                    "row_type": "section",
                    "name": section.pcaClass.get("pcaName", "-"),
                    "field": "pcaUri",
                })
            for q in section.qualities:
                for field, uri in (("pcaUri", q.pcaUri), ("uom", q.uom),
                                   ("internalUri", q.internalUri)):
                    _collect(uri, {
                        "section_id": section.id, "row_id": q.id,
                        "row_type": "quality", "name": q.pcaName,
                        "field": field,
                    })
            for a in section.activities:
                for field, uri in (("pcaUri", a.pcaUri), ("internalUri", a.internalUri)):
                    _collect(uri, {
                        "section_id": section.id, "row_id": a.id,
                        "row_type": "activity", "name": a.pcaName,
                        "field": field,
                    })

        violations: List[Dict] = []
        available = True

        well_formed_uris = list(uri_map.keys())

        if well_formed_uris:
            try:
                uri_results: Dict[str, bool] = await OntologyService.verify_uris(
                    well_formed_uris
                )
                for uri, is_valid in uri_results.items():
                    if not is_valid:
                        for info in uri_map.get(uri, []):
                            violations.append({
                                "section_id": info["section_id"],
                                "row_id": info["row_id"],
                                "row_type": info["row_type"],
                                "severity": "error",
                                "name": info["name"],
                                "message": f"URI not found in knowledge graph: {uri}",
                                "field": info["field"],
                                "uri": uri,
                            })
            except Exception as e:
                available = False
                logger.warning("Term existence check unavailable: %s", e)

        return violations, available

    # ── Layer 4: Class–Property Applicability ─────────────────────────

    @staticmethod
    async def validate_domain_range(sections) -> tuple[List[Dict], bool]:
        """
        For each (class, property) pair, verify that the property is defined
        as applicable to the class via an ``owl:someValuesFrom`` restriction
        in GraphDB. Both the PCA property (``pcaUri``) and the company
        property (``internalUri``) of every quality/activity row are checked;
        the latter resolves only once the company ontology declares its own
        restrictions on the PCA class.

        Only well-formed IRIs are sent — a single malformed URI (already
        flagged by the Layer 2 IRI Syntax check) would otherwise break the
        whole batched VALUES clause and mark this entire layer unavailable.

        Returns (violations, available).  ``available`` is False when
        GraphDB is unreachable.
        """
        violations: List[Dict] = []
        available = True

        quality_pair_to_info: Dict[tuple, List[Dict]] = {}
        activity_pair_to_info: Dict[tuple, List[Dict]] = {}

        def _collect(bucket, class_uri, uri, info):
            if uri and uri != "-" and ValidationService.validate_uri_format(uri)[0]:
                bucket.setdefault((class_uri, uri), []).append(info)

        for section in sections:
            if not (section.pcaClass and section.pcaClass.get("pcaUri")):
                continue
            class_uri = section.pcaClass["pcaUri"]
            class_name = section.pcaClass.get("pcaName", class_uri)

            for q in section.qualities:
                for field, uri in (("pcaUri", q.pcaUri), ("internalUri", q.internalUri)):
                    _collect(quality_pair_to_info, class_uri, uri, {
                        "section_id": section.id, "row_id": q.id,
                        "row_type": "quality", "name": q.pcaName,
                        "class_name": class_name, "field": field,
                    })

            for a in section.activities:
                for field, uri in (("pcaUri", a.pcaUri), ("internalUri", a.internalUri)):
                    _collect(activity_pair_to_info, class_uri, uri, {
                        "section_id": section.id, "row_id": a.id,
                        "row_type": "activity", "name": a.pcaName,
                        "class_name": class_name, "field": field,
                    })

        unique_quality_pairs = list(quality_pair_to_info.keys())
        unique_activity_pairs = list(activity_pair_to_info.keys())

        if unique_quality_pairs or unique_activity_pairs:
            try:
                applicability = await OntologyService.check_class_property_applicability(
                    unique_quality_pairs, unique_activity_pairs
                )
                valid_qualities = applicability["valid_qualities"]
                valid_activities = applicability["valid_activities"]

                for bucket, valid in ((quality_pair_to_info, valid_qualities),
                                      (activity_pair_to_info, valid_activities)):
                    for (class_uri, uri), infos in bucket.items():
                        if (class_uri, uri) in valid:
                            continue
                        for info in infos:
                            subject = (
                                f"Internal URI {uri} of '{info['name']}'"
                                if info["field"] == "internalUri"
                                else f"'{info['name']}'"
                            )
                            violations.append({
                                "section_id": info["section_id"],
                                "row_id": info["row_id"],
                                "row_type": info["row_type"],
                                "severity": "warning",
                                "name": info["name"],
                                "message": (
                                    f"{subject} is not defined as applicable to "
                                    f"'{info['class_name']}' in the knowledge graph"
                                ),
                                "field": info["field"],
                                "uri": uri,
                            })

            except Exception as e:
                available = False
                logger.warning("Applicability check unavailable: %s", e)

        return violations, available
