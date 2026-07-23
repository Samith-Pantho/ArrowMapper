from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.orm import Session
from typing import List, Dict, Any

from app.api.deps import get_db, get_current_user
from app.schemas.schemas import MappingsSaveRequest, MappingsResponse
from app.services.mapping_service import MappingService
from app.services.validation_service import ValidationService
from app.models.models import User

router = APIRouter(prefix="/api/v1/mappings", tags=["Mappings"])


@router.get("/{document_version_id}")
async def get_mappings(
    document_version_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        quality_mappings = MappingService.get_quality_mappings(
            db, document_version_id, current_user.company_id
        )
        potential_mappings = MappingService.get_potential_mappings(
            db, document_version_id, current_user.company_id
        )
        return MappingsResponse(
            quality=quality_mappings,
            potential=potential_mappings
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.put("/{document_version_id}")
async def save_mappings(
    req: Request,
    document_version_id: str,
    request: MappingsSaveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        ip_address = req.client.host if req.client else None
        quality_count = 0
        potential_count = 0
        errors = []
        
        if request.quality_mappings:
            success, message = MappingService.save_quality_mappings(
                db, document_version_id, current_user.company_id,
                [m.model_dump() for m in request.quality_mappings], current_user.user_id, ip_address
            )
            if success:
                quality_count = len(request.quality_mappings)
            else:
                errors.append(message)

        if request.potential_mappings:
            success, message = MappingService.save_potential_mappings(
                db, document_version_id, current_user.company_id,
                [m.model_dump() for m in request.potential_mappings], current_user.user_id, ip_address
            )
            if success:
                potential_count = len(request.potential_mappings)
            else:
                errors.append(message)
        
        if errors:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=", ".join(errors))
        
        return {
            "message": "Mappings saved successfully",
            "quality_count": quality_count,
            "potential_count": potential_count,
            "total_count": quality_count + potential_count
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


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


@router.patch("/{mapping_id}/validation-status")
async def update_mapping_status(
    req: Request,
    mapping_id: str,
    mapping_type: str = Query(..., enum=["quality", "potential"]),
    validation_status: str = Query(..., enum=["pending", "validated", "rejected"]),
    confidence_score: float = Query(None, ge=0.0, le=1.0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        ip_address = req.client.host if req.client else None
        success, message = MappingService.update_mapping_validation_status(
            db, mapping_id, mapping_type, validation_status,
            confidence_score, current_user.user_id, ip_address
        )
        if not success:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=message)
        return {"message": message}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")
