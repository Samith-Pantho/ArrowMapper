import logging
from typing import List, Dict, Any

from app.services.validation_service import ValidationService
from app.services.ontology_service import OntologyService

logger = logging.getLogger(__name__)


class OwlValidationService:
    """
    Layer 2: IRI format validation (RFC 3987 compliance).
    Layer 4: Domain/Range applicability via OWL someValuesFrom restrictions.
    """

    # ── Layer 2: IRI Format Validation ────────────────────────────────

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

    # ── Layer 4: Domain/Range Applicability ───────────────────────────

    @staticmethod
    async def validate_domain_range(sections) -> tuple[List[Dict], bool]:
        """
        For each (class, quality/activity) pair, verify that the property
        is defined as applicable to the class via an ``owl:someValuesFrom``
        restriction in the PCA RDL ontology.

        Returns (violations, available).  ``available`` is False when
        GraphDB is unreachable.
        """
        violations: List[Dict] = []
        available = True

        quality_pair_to_info: Dict[tuple, List[Dict]] = {}
        activity_pair_to_info: Dict[tuple, List[Dict]] = {}

        for section in sections:
            if not (section.pcaClass and section.pcaClass.get("pcaUri")):
                continue
            class_uri = section.pcaClass["pcaUri"]
            class_name = section.pcaClass.get("pcaName", class_uri)

            for q in section.qualities:
                # Only well-formed IRIs are sent to GraphDB — a single malformed
                # pcaUri (already flagged separately by the Layer 2 IRI-format
                # check) would otherwise break the whole batched VALUES clause
                # and mark this entire layer unavailable.
                if (q.pcaUri and q.pcaUri != "-"
                        and ValidationService.validate_uri_format(q.pcaUri)[0]):
                    pair = (class_uri, q.pcaUri)
                    quality_pair_to_info.setdefault(pair, []).append({
                        "section_id": section.id, "row_id": q.id,
                        "row_type": "quality", "name": q.pcaName,
                        "class_name": class_name,
                    })

            for a in section.activities:
                if (a.pcaUri and a.pcaUri != "-"
                        and ValidationService.validate_uri_format(a.pcaUri)[0]):
                    pair = (class_uri, a.pcaUri)
                    activity_pair_to_info.setdefault(pair, []).append({
                        "section_id": section.id, "row_id": a.id,
                        "row_type": "activity", "name": a.pcaName,
                        "class_name": class_name,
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

                for pair, infos in quality_pair_to_info.items():
                    if pair not in valid_qualities:
                        for info in infos:
                            violations.append({
                                "section_id": info["section_id"],
                                "row_id": info["row_id"],
                                "row_type": info["row_type"],
                                "severity": "warning",
                                "name": info["name"],
                                "message": (
                                    f"'{info['name']}' is not defined as applicable to "
                                    f"'{info['class_name']}' in the PCA RDL"
                                ),
                                "field": "pcaUri",
                            })

                for pair, infos in activity_pair_to_info.items():
                    if pair not in valid_activities:
                        for info in infos:
                            violations.append({
                                "section_id": info["section_id"],
                                "row_id": info["row_id"],
                                "row_type": info["row_type"],
                                "severity": "warning",
                                "name": info["name"],
                                "message": (
                                    f"'{info['name']}' is not defined as applicable to "
                                    f"'{info['class_name']}' in the PCA RDL"
                                ),
                                "field": "pcaUri",
                            })

            except Exception as e:
                available = False
                logger.warning("Domain/range check unavailable: %s", e)

        return violations, available
