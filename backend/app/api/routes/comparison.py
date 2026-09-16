from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import List
import io

from app.api.deps import get_db, get_standard_user
from app.models.models import User
from app.services.comparison_service import ComparisonService

router = APIRouter(prefix="/api/v1/comparison", tags=["Comparison"])


@router.get("/my-classes")
async def get_my_classes(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_standard_user),
):
    """
    Returns all PCA RDL classes mapped by the current user's company,
    each with the list of document versions that include the class.
    Versions are ordered newest first.
    """
    return ComparisonService.get_my_classes(db, current_user.company_id)


@router.get("/class-versions")
async def get_class_versions(
    class_uri: str = Query(...),
    company_id: str = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_standard_user),
):
    """
    Returns document versions from a specific company that include a given
    PCA RDL class. Used to populate the comparison-side version dropdown.
    """
    return ComparisonService.get_class_versions(db, class_uri, company_id)


@router.get("/version-class-data")
async def get_version_class_data(
    version_id: str = Query(...),
    class_uri: str = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_standard_user),
):
    """
    Returns quality and activity mapping data for a specific PCA RDL class
    from a specific document version, using the normalized tables.
    The company is inferred from DocumentHistory.company_id (the document owner).
    """
    return ComparisonService.get_version_class_data(db, version_id, class_uri)


class ComparisonExportItem(BaseModel):
    company_id: str
    document_id: str
    version_id: str
    class_uri: str


class ComparisonExportRequest(BaseModel):
    items: List[ComparisonExportItem]


@router.post("/export")
async def export_comparison(
    body: ComparisonExportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_standard_user)
):
    """Export comparison matrix as CSV, scoped to the exact (document version,
    class) selections the caller currently has on screen — one row set per
    company's specific document version, not every mapping the company owns."""
    if not body.items:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="At least one item is required")
    try:
        csv_data = ComparisonService.get_comparison_export(
            db, [item.model_dump() for item in body.items]
        )
        return StreamingResponse(
            io.StringIO(csv_data),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=comparison_export.csv"},
        )
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
