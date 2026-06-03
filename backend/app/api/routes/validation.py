import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict, Any, List, Optional

from app.api.deps import get_db, get_current_user
from app.models.models import User
from app.services.owl_validation_service import OwlValidationService
from app.services.shacl_validation_service import ShaclValidationService
from app.services.validation_service import ValidationService
from app.services.ontology_service import OntologyService
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/validation", tags=["Validation"])


# ── Request models ────────────────────────────────────────────────────

class QualityRow(BaseModel):
    id: str
    pcaName: str = ""
    pcaUri: str = ""
    symbol: str = ""
    uom: str = ""
    uomLabel: str = ""
    uomSymbol: str = ""
    internalName: str = ""
    internalUri: str = ""
    internalUnit: str = ""
    dataType: str = ""
    confidence: Optional[float] = None
    status: str = ""


class ActivityRow(BaseModel):
    id: str
    pcaName: str = ""
    pcaUri: str = ""
    internalName: str = ""
    internalUri: str = ""
    returnType: str = ""
    confidence: Optional[float] = None
    status: str = ""


class SectionData(BaseModel):
    id: str
    pcaClass: Optional[Dict[str, Any]] = None
    qualities: List[QualityRow] = []
    activities: List[ActivityRow] = []


class ValidateAllRequest(BaseModel):
    document_id: Optional[str] = None
    sections: List[SectionData] = []


# ── Existing endpoints ────────────────────────────────────────────────

@router.post("/owl/domain-range")
async def validate_domain_range(
    property_uri: str,
    source_class_uri: str,
    target_class_uri: str,
    current_user: User = Depends(get_current_user)
):
    try:
        return OwlValidationService.validate_domain_range(property_uri, source_class_uri, target_class_uri)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/owl/consistency")
async def check_consistency(current_user: User = Depends(get_current_user)):
    try:
        return OwlValidationService.check_consistency()
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/shacl/validate")
async def shacl_validate(
    mapping_data: List[Dict[str, Any]],
    current_user: User = Depends(get_current_user)
):
    try:
        return ShaclValidationService.validate_mapping(mapping_data)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


# ── Main validate-all endpoint ────────────────────────────────────────

@router.post("/validate")
async def validate_all(
    req: ValidateAllRequest,
    current_user: User = Depends(get_current_user),
):
    """
    3-layer validation pipeline:
      1. SHACL  — completeness / structural constraints
      2. OWL    — IRI format validation for all URIs
      3. URI    — SPARQL verification of PCA-side URIs against knowledge graph
                  (internalUri is company-owned and not verified via SPARQL)
    """

    # ── 1. SHACL: completeness checks ───────────────────────────────
    shacl_violations: List[Dict] = []
    for section in req.sections:
        for q in section.qualities:
            is_mapped = bool(q.internalName or q.internalUri)
            if is_mapped:
                if not q.internalName:
                    shacl_violations.append({
                        "section_id": section.id, "row_id": q.id, "row_type": "quality",
                        "severity": "warning", "name": q.pcaName,
                        "message": f"Quality '{q.pcaName}' has no internal name mapped",
                        "field": "internalName",
                    })
                if not q.internalUri:
                    shacl_violations.append({
                        "section_id": section.id, "row_id": q.id, "row_type": "quality",
                        "severity": "warning", "name": q.pcaName,
                        "message": f"Quality '{q.pcaName}' has no internal URI mapped",
                        "field": "internalUri",
                    })
                if not q.internalUnit:
                    shacl_violations.append({
                        "section_id": section.id, "row_id": q.id, "row_type": "quality",
                        "severity": "warning", "name": q.pcaName,
                        "message": f"Quality '{q.pcaName}' has no internal unit mapped",
                        "field": "internalUnit",
                    })
                if not q.dataType:
                    shacl_violations.append({
                        "section_id": section.id, "row_id": q.id, "row_type": "quality",
                        "severity": "warning", "name": q.pcaName,
                        "message": f"Quality '{q.pcaName}' has no data type mapped",
                        "field": "dataType",
                    })
            else:
                shacl_violations.append({
                    "section_id": section.id, "row_id": q.id, "row_type": "quality",
                    "severity": "warning", "name": q.pcaName,
                    "message": f"Quality '{q.pcaName}' has no internal mapping",
                    "field": "row",
                })
        for a in section.activities:
            is_mapped = bool(a.internalName or a.internalUri)
            if is_mapped:
                if not a.internalName:
                    shacl_violations.append({
                        "section_id": section.id, "row_id": a.id, "row_type": "activity",
                        "severity": "warning", "name": a.pcaName,
                        "message": f"Activity '{a.pcaName}' has no internal name mapped",
                        "field": "internalName",
                    })
                if not a.internalUri:
                    shacl_violations.append({
                        "section_id": section.id, "row_id": a.id, "row_type": "activity",
                        "severity": "warning", "name": a.pcaName,
                        "message": f"Activity '{a.pcaName}' has no internal URI mapped",
                        "field": "internalUri",
                    })
                if not a.returnType:
                    shacl_violations.append({
                        "section_id": section.id, "row_id": a.id, "row_type": "activity",
                        "severity": "warning", "name": a.pcaName,
                        "message": f"Activity '{a.pcaName}' has no return type mapped",
                        "field": "returnType",
                    })
            else:
                shacl_violations.append({
                    "section_id": section.id, "row_id": a.id, "row_type": "activity",
                    "severity": "warning", "name": a.pcaName,
                    "message": f"Activity '{a.pcaName}' has no internal mapping",
                    "field": "row",
                })

    # ── 2. OWL: IRI format validation ───────────────────────────────
    owl_violations: List[Dict] = []
    for section in req.sections:
        for q in section.qualities:
            for field, uri in [("internalUri", q.internalUri), ("pcaUri", q.pcaUri), ("uom", q.uom)]:
                if uri and uri != "-":
                    valid, msg = ValidationService.validate_uri_format(uri)
                    if not valid:
                        owl_violations.append({
                            "section_id": section.id, "row_id": q.id, "row_type": "quality",
                            "severity": "error", "name": q.pcaName,
                            "message": f"Invalid IRI for '{q.pcaName}': {msg}",
                            "field": field,
                        })
        for a in section.activities:
            for field, uri in [("internalUri", a.internalUri), ("pcaUri", a.pcaUri)]:
                if uri and uri != "-":
                    valid, msg = ValidationService.validate_uri_format(uri)
                    if not valid:
                        owl_violations.append({
                            "section_id": section.id, "row_id": a.id, "row_type": "activity",
                            "severity": "error", "name": a.pcaName,
                            "message": f"Invalid IRI for '{a.pcaName}': {msg}",
                            "field": field,
                        })

    # ── 3. URI verification via SPARQL (PCA-side URIs only) ─────────
    uri_violations: List[Dict] = []
    uri_map: Dict[str, List[Dict]] = {}
    for section in req.sections:
        if section.pcaClass and section.pcaClass.get("pcaUri"):
            uri_map.setdefault(section.pcaClass["pcaUri"], []).append({
                "section_id": section.id, "row_id": None, "row_type": "section",
                "name": section.pcaClass.get("pcaName", "-"), "field": "pcaUri",
            })
        for q in section.qualities:
            if q.pcaUri and q.pcaUri != "-":
                uri_map.setdefault(q.pcaUri, []).append({
                    "section_id": section.id, "row_id": q.id, "row_type": "quality",
                    "name": q.pcaName, "field": "pcaUri",
                })
            if q.uom and q.uom != "-":
                uri_map.setdefault(q.uom, []).append({
                    "section_id": section.id, "row_id": q.id, "row_type": "quality",
                    "name": q.pcaName, "field": "uom",
                })
            if q.internalUri:
                uri_map.setdefault(q.internalUri, []).append({
                    "section_id": section.id, "row_id": q.id, "row_type": "quality",
                    "name": q.pcaName, "field": "internalUri",
                })
        for a in section.activities:
            if a.pcaUri and a.pcaUri != "-":
                uri_map.setdefault(a.pcaUri, []).append({
                    "section_id": section.id, "row_id": a.id, "row_type": "activity",
                    "name": a.pcaName, "field": "pcaUri",
                })
            if a.internalUri:
                uri_map.setdefault(a.internalUri, []).append({
                    "section_id": section.id, "row_id": a.id, "row_type": "activity",
                    "name": a.pcaName, "field": "internalUri",
                })

    uri_check_available = True
    dr_available = True  # domain/range check shares GraphDB availability
    if uri_map:
        try:
            uri_results: Dict[str, bool] = await OntologyService.verify_uris(list(uri_map.keys()))
            for uri, is_valid in uri_results.items():
                if not is_valid:
                    for info in uri_map.get(uri, []):
                        uri_violations.append({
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
            uri_check_available = False
            dr_available = False
            logger.warning("URI verification service unavailable: %s", e)

    # ── 4. Domain/Range: OWL someValuesFrom applicability check ─────
    dr_violations: List[Dict] = []
    if dr_available:
        quality_pair_to_info: Dict[tuple, List[Dict]] = {}
        activity_pair_to_info: Dict[tuple, List[Dict]] = {}

        for section in req.sections:
            if not (section.pcaClass and section.pcaClass.get("pcaUri")):
                continue
            class_uri = section.pcaClass["pcaUri"]
            class_name = section.pcaClass.get("pcaName", class_uri)

            for q in section.qualities:
                if q.pcaUri and q.pcaUri != "-":
                    pair = (class_uri, q.pcaUri)
                    quality_pair_to_info.setdefault(pair, []).append({
                        "section_id": section.id, "row_id": q.id, "row_type": "quality",
                        "name": q.pcaName, "class_name": class_name,
                    })

            for a in section.activities:
                if a.pcaUri and a.pcaUri != "-":
                    pair = (class_uri, a.pcaUri)
                    activity_pair_to_info.setdefault(pair, []).append({
                        "section_id": section.id, "row_id": a.id, "row_type": "activity",
                        "name": a.pcaName, "class_name": class_name,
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
                            dr_violations.append({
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
                            dr_violations.append({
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
                dr_available = False
                logger.warning("Domain/range check unavailable: %s", e)

    # ── Build section counts ─────────────────────────────────────────
    section_counts: Dict[str, Dict] = {s.id: {"errorCount": 0, "warningCount": 0} for s in req.sections}
    for v in shacl_violations + owl_violations + uri_violations + dr_violations:
        sid = v.get("section_id")
        if sid in section_counts:
            if v.get("severity") == "warning":
                section_counts[sid]["warningCount"] += 1
            else:
                section_counts[sid]["errorCount"] += 1

    # ── Format violations for response ──────────────────────────────
    def fmt(violations: List[Dict]) -> List[Dict]:
        return [
            {
                "title": v["message"],
                "description": (
                    f"{v.get('name', '-')} · {v.get('row_type', '-').capitalize()}"
                    + (f" · Field: {v.get('field', '')}" if v.get("field") else "")
                ),
                "section_id": v.get("section_id"),
                "row_id": v.get("row_id"),
                "row_type": v.get("row_type"),
                "severity": v.get("severity", "error"),
                "field": v.get("field"),
                "uri": v.get("uri"),
            }
            for v in violations
        ]

    def layer_status(violations: List[Dict]) -> str:
        if not violations:
            return "pass"
        return "warning" if all(v.get("severity") == "warning" for v in violations) else "error"

    shacl_st = layer_status(shacl_violations)
    owl_st = layer_status(owl_violations)
    uri_st = layer_status(uri_violations)
    dr_st = layer_status(dr_violations)
    overall = (
        "error" if (owl_st == "error" or uri_st == "error")
        else "warning" if (shacl_st != "pass" or dr_st == "warning")
        else "pass"
    )

    return {
        "owl": {"status": owl_st, "violations": fmt(owl_violations)},
        "shacl": {"status": shacl_st, "violations": fmt(shacl_violations)},
        "uri": {
            "status": uri_st if uri_check_available else "unavailable",
            "violations": fmt(uri_violations),
            "available": uri_check_available,
        },
        "domain_range": {
            "status": dr_st if dr_available else "unavailable",
            "violations": fmt(dr_violations),
            "available": dr_available,
        },
        "sections": [
            {"section_id": sid, "errorCount": counts["errorCount"], "warningCount": counts["warningCount"]}
            for sid, counts in section_counts.items()
        ],
        "overall_status": overall,
    }
