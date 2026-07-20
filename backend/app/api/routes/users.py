from fastapi import APIRouter, Depends, HTTPException, status, Request, Query
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session
from typing import Optional

from app.api.deps import get_db, get_system_admin_user
from app.models.models import User
from app.services.user_service import UserService, VALID_ROLES
from app.services.audit_service import log_audit

router = APIRouter(prefix="/api/v1/users", tags=["Users"])


class RoleUpdate(BaseModel):
    role: str

    @field_validator("role")
    @classmethod
    def validate_role(cls, v):
        if v not in VALID_ROLES:
            raise ValueError(f"Role must be one of {VALID_ROLES}")
        return v


@router.get("/")
async def list_users(
    search: Optional[str] = Query(None),
    company_id: Optional[str] = Query(None),
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_system_admin_user),
):
    """System company admins only: List users, optionally filtered by name/email search and company."""
    try:
        users, total = UserService.get_users(db, search=search, company_id=company_id, skip=skip, limit=limit)
        return {"total": total, "users": users}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.patch("/{user_id}/role")
async def update_user_role(
    request: Request,
    user_id: str,
    body: RoleUpdate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_system_admin_user),
):
    """System company admins only: Promote a user to admin, or demote an admin back to user."""
    if user_id == current_admin.user_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot change your own role")

    ip = request.client.host if request.client else None
    try:
        user = UserService.update_role(db, user_id, body.role)
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        log_audit(
            db,
            user_id=current_admin.user_id,
            action_type="USER_ROLE_UPDATE",
            entity_type="user",
            entity_id=user_id,
            log_type="success",
            details={"new_role": body.role, "target_email": user["email"]},
            ip_address=ip,
        )
        return user
    except HTTPException:
        raise
    except Exception as e:
        log_audit(
            db,
            user_id=current_admin.user_id,
            action_type="USER_ROLE_UPDATE",
            entity_type="user",
            entity_id=user_id,
            log_type="error",
            details={"new_role": body.role, "error": str(e)},
            ip_address=ip,
        )
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
