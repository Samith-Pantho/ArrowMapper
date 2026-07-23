import logging
from fastapi import APIRouter, Depends, HTTPException, status
from typing import Dict, Any, List, Optional

from app.api.deps import get_current_user
from app.models.models import User
from app.services.owl_validation_service import OwlValidationService
from app.services.shacl_validation_service import ShaclValidationService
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


# ── Standalone layer endpoints ────────────────────────────────────────

@router.post("/shacl/completeness")
async def shacl_completeness(
    req: ValidateAllRequest,
    current_user: User = Depends(get_current_user),
):
    """Layer 1: SHACL completeness check on mapping rows."""
    try:
        violations = ShaclValidationService.validate_completeness(req.sections)
        return {
            "status": _layer_status(violations),
            "violations": _fmt(violations),
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.post("/owl/iri-validation")
async def owl_iri_validation(
    req: ValidateAllRequest,
    current_user: User = Depends(get_current_user),
):
    """Layer 2: IRI format validation (RFC 3987) on all URI fields."""
    try:
        violations = OwlValidationService.validate_iri_format(req.sections)
        return {
            "status": _layer_status(violations),
            "violations": _fmt(violations),
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.post("/shacl/uri-verification")
async def shacl_uri_verification(
    req: ValidateAllRequest,
    current_user: User = Depends(get_current_user),
):
    """Layer 3: Verify PCA-side URIs exist in the knowledge graph via SPARQL."""
    try:
        violations, available = await ShaclValidationService.verify_uris(
            req.sections
        )
        return {
            "status": _layer_status(violations) if available else "unavailable",
            "violations": _fmt(violations),
            "available": available,
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.post("/owl/domain-range")
async def owl_domain_range(
    req: ValidateAllRequest,
    current_user: User = Depends(get_current_user),
):
    """Layer 4: OWL domain/range applicability via someValuesFrom restrictions."""
    try:
        violations, available = await OwlValidationService.validate_domain_range(
            req.sections
        )
        return {
            "status": _layer_status(violations) if available else "unavailable",
            "violations": _fmt(violations),
            "available": available,
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


# ── Main validate-all endpoint ────────────────────────────────────────

@router.post("/validate")
async def validate_all(
    req: ValidateAllRequest,
    current_user: User = Depends(get_current_user),
):
    """
    4-layer validation pipeline:
      1. SHACL  — completeness / structural constraints
      2. OWL    — IRI format validation for all URIs
      3. URI    — SPARQL verification of PCA-side URIs against knowledge graph
                  (internalUri is company-owned and not verified via SPARQL)
      4. Domain/Range — OWL someValuesFrom applicability check
    """

    # ── 1. SHACL: completeness checks ───────────────────────────────
    shacl_violations = ShaclValidationService.validate_completeness(req.sections)

    # ── 2. OWL: IRI format validation ───────────────────────────────
    owl_violations = OwlValidationService.validate_iri_format(req.sections)

    # ── 3. URI verification via SPARQL (PCA-side URIs only) ─────────
    uri_violations, uri_check_available = await ShaclValidationService.verify_uris(
        req.sections
    )

    # ── 4. Domain/Range: OWL someValuesFrom applicability check ─────
    dr_available = uri_check_available  # shares GraphDB availability
    if dr_available:
        dr_violations, dr_available = await OwlValidationService.validate_domain_range(
            req.sections
        )
    else:
        dr_violations: List[Dict] = []

    # ── Build section counts ─────────────────────────────────────────
    section_counts: Dict[str, Dict] = {
        s.id: {"errorCount": 0, "warningCount": 0} for s in req.sections
    }
    for v in shacl_violations + owl_violations + uri_violations + dr_violations:
        sid = v.get("section_id")
        if sid in section_counts:
            if v.get("severity") == "warning":
                section_counts[sid]["warningCount"] += 1
            else:
                section_counts[sid]["errorCount"] += 1

    # ── Compute statuses ────────────────────────────────────────────
    shacl_st = _layer_status(shacl_violations)
    owl_st = _layer_status(owl_violations)
    uri_st = _layer_status(uri_violations)
    dr_st = _layer_status(dr_violations)
    overall = (
        "error" if (owl_st == "error" or uri_st == "error")
        else "warning" if (shacl_st != "pass" or dr_st == "warning")
        else "pass"
    )

    return {
        "owl": {"status": owl_st, "violations": _fmt(owl_violations)},
        "shacl": {"status": shacl_st, "violations": _fmt(shacl_violations)},
        "uri": {
            "status": uri_st if uri_check_available else "unavailable",
            "violations": _fmt(uri_violations),
            "available": uri_check_available,
        },
        "domain_range": {
            "status": dr_st if dr_available else "unavailable",
            "violations": _fmt(dr_violations),
            "available": dr_available,
        },
        "sections": [
            {
                "section_id": sid,
                "errorCount": counts["errorCount"],
                "warningCount": counts["warningCount"],
            }
            for sid, counts in section_counts.items()
        ],
        "overall_status": overall,
    }


# ── Helper functions ──────────────────────────────────────────────────

def _fmt(violations: List[Dict]) -> List[Dict]:
    """Format violations for the API response."""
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


def _layer_status(violations: List[Dict]) -> str:
    """Derive layer status from its violation list."""
    if not violations:
        return "pass"
    return (
        "warning"
        if all(v.get("severity") == "warning" for v in violations)
        else "error"
    )
