from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import List, Optional, Tuple

from app.models.models import User, Company

VALID_ROLES = ("user", "admin")

# Explicit column selection — password_hash is never included in the SELECT,
# so it never leaves the database for this read path.
_USER_COLUMNS = (
    User.user_id,
    User.email,
    User.full_name,
    User.company_id,
    Company.company_name,
    User.role,
    User.status,
    User.last_login,
    User.created_at,
)


def _row_to_dict(row) -> dict:
    return {
        "user_id": row.user_id,
        "email": row.email,
        "full_name": row.full_name,
        "company_id": row.company_id,
        "company_name": row.company_name,
        "role": row.role,
        "status": row.status,
        "last_login": row.last_login.isoformat() if row.last_login else None,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


class UserService:

    @classmethod
    def get_users(
        cls,
        db: Session,
        search: Optional[str] = None,
        company_id: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> Tuple[List[dict], int]:
        query = db.query(*_USER_COLUMNS).join(Company, Company.company_id == User.company_id)

        if company_id:
            query = query.filter(User.company_id == company_id)
        if search and search.strip():
            like = f"%{search.strip()}%"
            query = query.filter(or_(User.full_name.ilike(like), User.email.ilike(like)))

        total = query.count()
        rows = query.order_by(User.full_name).offset(skip).limit(limit).all()
        return [_row_to_dict(r) for r in rows], total

    @classmethod
    def update_role(cls, db: Session, user_id: str, role: str) -> Optional[dict]:
        if role not in VALID_ROLES:
            raise ValueError(f"Role must be one of {VALID_ROLES}")

        user = db.query(User).filter(User.user_id == user_id).first()
        if not user:
            return None

        user.role = role
        db.commit()

        row = (
            db.query(*_USER_COLUMNS)
            .join(Company, Company.company_id == User.company_id)
            .filter(User.user_id == user_id)
            .first()
        )
        return _row_to_dict(row)
