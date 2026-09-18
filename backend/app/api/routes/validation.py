import logging
from fastapi import APIRouter, Depends, HTTPException, status
from typing import Dict, Any, List, Optional

from app.api.deps import get_standard_user
from app.models.models import User
from app.services.validation_service import ValidationService
from pydantic import BaseModel, field_validator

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
    status: str = ""


class ActivityRow(BaseModel):
    id: str
    pcaName: str = ""
    pcaUri: str = ""
    internalName: str = ""
    internalUri: str = ""
    returnType: str = ""
    status: str = ""


class SectionData(BaseModel):
    id: str
    pcaClass: Optional[Dict[str, Any]] = None
    qualities: List[QualityRow] = []
    activities: List[ActivityRow] = []

    @field_validator("pcaClass", mode="before")
    @classmethod
    def _normalise_pca_class(cls, value):
        """Accept both class shapes and expose the one the pipeline reads.

        The document editor stores the selected class as
        ``{classUri, classLabel}`` (the CascadingDropdowns option shape), while
        the pipeline layers read ``pcaClass["pcaUri"]`` / ``["pcaName"]``.
        Without this the Term Existence layer never sees the class URI and the
        Applicability layer skips the whole section.
        """
        if value is None:
            return None
        if isinstance(value, str):
            value = {"pcaUri": value}
        if not isinstance(value, dict):
            return value
        out = dict(value)
        if not out.get("pcaUri") and out.get("classUri"):
            out["pcaUri"] = out["classUri"]
        if not out.get("pcaName") and out.get("classLabel"):
            out["pcaName"] = out["classLabel"]
        return out


class ValidateAllRequest(BaseModel):
    document_id: Optional[str] = None
    sections: List[SectionData] = []


# ── Main validate-all endpoint ────────────────────────────────────────
# The four validation layers (Completeness, IRI Syntax, Term Existence,
# Class–Property Applicability) are invoked internally by this single
# pipeline endpoint rather than being exposed as separate standalone routes.

@router.post("/validate")
async def validate_all(
    req: ValidateAllRequest,
    current_user: User = Depends(get_standard_user),
):
    """
    4-layer validation pipeline:
      1. Completeness   — required fields on mapped rows
      2. IRI Syntax     — RFC 3987 conformance of every URI field
      3. Term Existence — SPARQL check that every well-formed URI (class,
                          pcaUri, uom and internalUri) exists in the
                          knowledge graph
      4. Class–Property Applicability — OWL someValuesFrom check that each
                          quality/activity (pcaUri and internalUri) is
                          applicable to its class
    """

    # ── 1. Completeness ─────────────────────────────────────────────
    completeness_violations = ValidationService.validate_completeness(req.sections)

    # ── 2. IRI Syntax ───────────────────────────────────────────────
    iri_violations = ValidationService.validate_iri_format(req.sections)

    # ── 3. Term Existence via SPARQL ────────────────────────────────
    term_violations, term_check_available = await ValidationService.verify_uris(
        req.sections
    )

    # ── 4. Class–Property Applicability (OWL someValuesFrom) ────────
    applicability_available = term_check_available  # shares GraphDB availability
    if applicability_available:
        applicability_violations, applicability_available = (
            await ValidationService.validate_domain_range(req.sections)
        )
    else:
        applicability_violations: List[Dict] = []

    # ── Build section counts ─────────────────────────────────────────
    section_counts: Dict[str, Dict] = {
        s.id: {"errorCount": 0, "warningCount": 0} for s in req.sections
    }
    for v in (completeness_violations + iri_violations
              + term_violations + applicability_violations):
        sid = v.get("section_id")
        if sid in section_counts:
            if v.get("severity") == "warning":
                section_counts[sid]["warningCount"] += 1
            else:
                section_counts[sid]["errorCount"] += 1

    # ── Compute statuses ────────────────────────────────────────────
    completeness_st = _layer_status(completeness_violations)
    iri_st = _layer_status(iri_violations)
    term_st = _layer_status(term_violations)
    applicability_st = _layer_status(applicability_violations)
    degraded = not (term_check_available and applicability_available)
    overall = ("error" if (iri_st == "error" or term_st == "error")
            else "incomplete" if degraded
            else "warning" if (completeness_st != "pass" or applicability_st == "warning")
            else "pass")

    return {
        "completeness": {
            "status": completeness_st,
            "violations": _fmt(completeness_violations),
        },
        "iri_syntax": {
            "status": iri_st,
            "violations": _fmt(iri_violations),
        },
        "term_existence": {
            "status": term_st if term_check_available else "unavailable",
            "violations": _fmt(term_violations),
            "available": term_check_available,
        },
        "applicability": {
            "status": applicability_st if applicability_available else "unavailable",
            "violations": _fmt(applicability_violations),
            "available": applicability_available,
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


# ── Inline row validation ─────────────────────────────────────────────
# Per-row batch validation used by the document editor on blur/focus-out.
# Formerly exposed under /api/v1/mappings/{document_version_id}/validate-inline;
# relocated here so all validation endpoints live under a single module.

@router.post("/{document_version_id}/validate-inline")
async def validate_inline_mappings(
    document_version_id: str,
    rows: List[Dict[str, Any]],
    current_user: User = Depends(get_standard_user)
):
    try:
        validation_results = ValidationService.validate_inline_mappings(rows)
        return validation_results
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")
