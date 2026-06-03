from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List
import io

from app.api.deps import get_db, get_current_user
from app.models.models import User
from app.services.comparison_service import ComparisonService

router = APIRouter(prefix="/api/v1/comparison", tags=["Comparison"])


@router.get("/")
async def compare_companies(
    company_ids: List[str] = Query(...),
    mapping_type: str = Query("quality", enum=["quality", "potential"]),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Compare ontology mappings across multiple companies."""
    try:
        return ComparisonService.compare_companies(db, company_ids, mapping_type)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/export")
async def export_comparison(
    company_ids: List[str] = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Export comparison matrix as CSV."""
    try:
        csv_data = ComparisonService.get_comparison_export(db, company_ids)
        return StreamingResponse(
            io.StringIO(csv_data),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=comparison_export.csv"},
        )
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
