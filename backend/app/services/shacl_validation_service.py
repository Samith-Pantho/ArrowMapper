import logging
from typing import List, Dict, Any

from app.services.validation_service import ValidationService
from app.services.ontology_service import OntologyService

logger = logging.getLogger(__name__)


class ShaclValidationService:
    """
    Layer 1: SHACL-inspired completeness checks.
    Layer 3: URI verification against the PCA RDL knowledge graph via SPARQL.
    """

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

    # ── Layer 3: URI Verification ─────────────────────────────────────

    @staticmethod
    async def verify_uris(sections) -> tuple[List[Dict], bool]:
        """
        Verify that PCA-side URIs (pcaUri on sections, qualities, activities;
        uom on qualities) exist in the knowledge graph via SPARQL.

        Returns (violations, available).  ``available`` is False when
        GraphDB is unreachable.
        """
        uri_map: Dict[str, List[Dict]] = {}

        for section in sections:
            if section.pcaClass and section.pcaClass.get("pcaUri"):
                uri_map.setdefault(section.pcaClass["pcaUri"], []).append({
                    "section_id": section.id, "row_id": None,
                    "row_type": "section",
                    "name": section.pcaClass.get("pcaName", "-"),
                    "field": "pcaUri",
                })
            for q in section.qualities:
                if q.pcaUri and q.pcaUri != "-":
                    uri_map.setdefault(q.pcaUri, []).append({
                        "section_id": section.id, "row_id": q.id,
                        "row_type": "quality", "name": q.pcaName,
                        "field": "pcaUri",
                    })
                if q.uom and q.uom != "-":
                    uri_map.setdefault(q.uom, []).append({
                        "section_id": section.id, "row_id": q.id,
                        "row_type": "quality", "name": q.pcaName,
                        "field": "uom",
                    })
            for a in section.activities:
                if a.pcaUri and a.pcaUri != "-":
                    uri_map.setdefault(a.pcaUri, []).append({
                        "section_id": section.id, "row_id": a.id,
                        "row_type": "activity", "name": a.pcaName,
                        "field": "pcaUri",
                    })

        violations: List[Dict] = []
        available = True

        # Only send syntactically valid IRIs — malformed ones are already
        # flagged by Layer 2 and would break the SPARQL VALUES clause.
        well_formed_uris = [
            u for u in uri_map.keys()
            if ValidationService.validate_uri_format(u)[0]
        ]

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
                logger.warning("URI verification service unavailable: %s", e)

        return violations, available
