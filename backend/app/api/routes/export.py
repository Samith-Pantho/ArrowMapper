from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user, require_document_version_access
from app.models.models import User
from app.services.export_service import ExportService

router = APIRouter(prefix="/api/v1/export", tags=["Export"])


@router.get("/semantic-contract/{document_version_id}")
async def export_semantic_contract(
    document_version_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Export standard JSON payload representing the semantic contract."""
    try:
        require_document_version_access(db, document_version_id, current_user)
        contract = ExportService.export_semantic_contract(db, document_version_id)
        if not contract:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document version not found")
        return contract
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
