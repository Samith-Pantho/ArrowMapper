from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Dict, Any

from app.api.deps import get_current_user
from app.services.validation_service import ValidationService
from app.models.models import User

router = APIRouter(prefix="/api/v1/mappings", tags=["Mappings"])


@router.post("/{document_version_id}/validate-inline")
async def validate_inline_mappings(
    document_version_id: str,
    rows: List[Dict[str, Any]],
    current_user: User = Depends(get_current_user)
):
    try:
        validation_results = ValidationService.validate_inline_mappings(rows)
        return validation_results
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")
