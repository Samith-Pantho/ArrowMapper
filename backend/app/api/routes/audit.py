from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from datetime import datetime
from typing import Optional

from app.api.deps import get_db, get_admin_user, get_current_user
from app.models.models import User, AuditLog
from app.services.audit_service import AUDIT_ACTIONS, AUDIT_LOG_TYPES

router = APIRouter(prefix="/api/v1/audit", tags=["Audit"])


@router.get("/actions")
async def get_audit_actions(current_user: User = Depends(get_current_user)):
    """Return the canonical list of audit action types."""
    return {"actions": AUDIT_ACTIONS}


@router.get("/types")
async def get_audit_types(current_user: User = Depends(get_current_user)):
    """Return the canonical list of audit log types."""
    return {"types": AUDIT_LOG_TYPES}


@router.get("/users")
async def get_audit_users(
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_admin_user),
):
    """Admin only: Return all users that appear in audit logs (for filter dropdown)."""
    try:
        users = db.query(User).filter(User.status != "deleted").order_by(User.full_name).all()
        return [
            {"user_id": u.user_id, "full_name": u.full_name or u.email, "email": u.email}
            for u in users
        ]
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/")
async def get_audit_logs(
    entity_id: Optional[str] = Query(None),
    action_type: Optional[str] = Query(None),
    log_type: Optional[str] = Query(None),
    user_id: Optional[str] = Query(None),
    from_date: Optional[str] = Query(None, description="ISO date string, e.g. 2026-01-01"),
    to_date: Optional[str] = Query(None, description="ISO date string, e.g. 2026-12-31"),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get audit logs with optional filters."""
    try:
        q = db.query(AuditLog)

        if current_user.role != "admin":
            q = q.join(User, AuditLog.user_id == User.user_id).filter(User.company_id == current_user.company_id)

        if entity_id:
            q = q.filter(AuditLog.entity_id == entity_id)
        if action_type:
            q = q.filter(AuditLog.action_type == action_type)
        if log_type:
            q = q.filter(AuditLog.log_type == log_type)
        if user_id:
            q = q.filter(AuditLog.user_id == user_id)
        if from_date:
            q = q.filter(AuditLog.create_dt >= datetime.fromisoformat(from_date))
        if to_date:
            to_dt = datetime.fromisoformat(to_date).replace(hour=23, minute=59, second=59)
            q = q.filter(AuditLog.create_dt <= to_dt)

        total = q.count()
        logs = q.order_by(desc(AuditLog.create_dt), AuditLog.audit_log_id).offset(skip).limit(limit).all()

        return {
            "total": total,
            "logs": [
                {
                    "audit_log_id": log.audit_log_id,
                    "timestamp": log.create_dt.isoformat() if log.create_dt else None,
                    "user_id": log.user_id,
                    "user_name": log.user.full_name if log.user else None,
                    "actionType": log.action_type,
                    "logType": log.log_type or "info",
                    "message": log.details or "",
                    "ipAddress": log.ip_address,
                }
                for log in logs
            ],
        }
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
