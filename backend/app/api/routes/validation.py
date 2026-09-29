import logging
from fastapi import APIRouter, Depends, HTTPException, status
from typing import Dict, Any, List

from app.api.deps import get_standard_user
from app.models.models import User
from app.services.validation_service import ValidationService
from app.schemas.schemas import QualityRow, ActivityRow, SectionData, ValidateAllRequest

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/validation", tags=["Validation"])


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

    return await ValidationService.validate_sections(req.sections)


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
