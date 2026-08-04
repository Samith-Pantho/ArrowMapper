from fastapi import APIRouter, Depends, HTTPException, status, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import Optional

from app.api.deps import get_db, get_admin_user, get_current_user
from app.models.models import User
from app.services.company_service import CompanyService
from app.services.audit_service import log_audit

router = APIRouter(prefix="/api/v1/companies", tags=["Companies"])


class CompanyCreate(BaseModel):
    company_name: str
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None


class CompanyUpdate(BaseModel):
    company_name: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None


@router.get("/")
async def list_companies(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_admin_user),
):
    """Admin only: List all active companies."""
    try:
        return CompanyService.get_companies(db, skip=skip, limit=limit)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_company(
    request: Request,
    body: CompanyCreate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_admin_user),
):
    """Admin only: Register a new company."""
    if not body.company_name or not body.company_name.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Company name is required")
    ip = request.client.host if request.client else None
    try:
        company = CompanyService.create_company(
            db,
            name=body.company_name.strip(),
            email=body.contact_email,
            phone=body.contact_phone,
        )
        log_audit(
            db,
            user_id=current_admin.user_id,
            action_type="COMPANY_CREATE",
            entity_type="company",
            entity_id=company["company_id"],
            log_type="success",
            details={"company_name": company["company_name"]},
            ip_address=ip,
        )
        return company
    except HTTPException:
        raise
    except Exception as e:
        log_audit(
            db,
            user_id=current_admin.user_id,
            action_type="COMPANY_CREATE",
            entity_type="company",
            entity_id=None,
            log_type="error",
            details={"company_name": body.company_name, "error": str(e)},
            ip_address=ip,
        )
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/{company_id}")
async def get_company(
    company_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get company details."""
    if current_user.company_id != company_id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized")
    try:
        company = CompanyService.get_company(db, company_id)
        if not company:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company not found")
        return company
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.put("/{company_id}")
async def update_company(
    request: Request,
    company_id: str,
    body: CompanyUpdate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_admin_user),
):
    """Admin only: Update a company."""
    ip = request.client.host if request.client else None
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    if not updates:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields to update")
    try:
        company = CompanyService.update_company(db, company_id, updates)
        if not company:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company not found")
        log_audit(
            db,
            user_id=current_admin.user_id,
            action_type="COMPANY_UPDATE",
            entity_type="company",
            entity_id=company_id,
            log_type="success",
            details={"company_name": company["company_name"]},
            ip_address=ip,
        )
        return company
    except HTTPException:
        raise
    except Exception as e:
        log_audit(
            db,
            user_id=current_admin.user_id,
            action_type="COMPANY_UPDATE",
            entity_type="company",
            entity_id=company_id,
            log_type="error",
            details={"company_name": None, "error": str(e)},
            ip_address=ip,
        )
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.delete("/{company_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_company(
    request: Request,
    company_id: str,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_admin_user),
):
    """Admin only: Soft-delete a company (sets status to 'deleted')."""
    ip = request.client.host if request.client else None
    try:
        company = CompanyService.get_company(db, company_id)
        if not company:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company not found")
        deleted = CompanyService.delete_company(db, company_id)
        if not deleted:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company not found")
        log_audit(
            db,
            user_id=current_admin.user_id,
            action_type="COMPANY_DELETE",
            entity_type="company",
            entity_id=company_id,
            log_type="success",
            details={"company_name": company["company_name"]},
            ip_address=ip,
        )
    except HTTPException:
        raise
    except Exception as e:
        log_audit(
            db,
            user_id=current_admin.user_id,
            action_type="COMPANY_DELETE",
            entity_type="company",
            entity_id=company_id,
            log_type="error",
            details={"company_name": company["company_name"] if 'company' in locals() and company else None, "error": str(e)},
            ip_address=ip,
        )
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
