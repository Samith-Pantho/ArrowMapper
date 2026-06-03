from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.api.deps import get_db, get_current_user
from app.models.models import User
from app.services.review_service import ReviewService

router = APIRouter(prefix="/api/v1/reviews", tags=["Reviews"])


@router.get("/queue")
async def get_review_queue(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get the mapping review queue for the current user's company."""
    try:
        return ReviewService.get_review_queue(db, current_user.company_id)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
