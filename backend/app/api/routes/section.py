from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict, Any

from app.api.deps import get_db, get_current_user
from app.models.models import User
from app.services.section_service import SectionService

router = APIRouter(prefix="/api/v1/sections", tags=["Sections"])


@router.get("/{document_id}")
async def list_sections(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all sections within a document."""
    try:
        return SectionService.get_sections(db, document_id)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.put("/{document_id}/{section_id}")
async def update_section(
    document_id: str,
    section_id: str,
    data: Dict[str, Any],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a specific section in a document."""
    try:
        success = SectionService.update_section(db, document_id, section_id, data)
        if not success:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Failed to update section")
        return {"message": "Section updated"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
