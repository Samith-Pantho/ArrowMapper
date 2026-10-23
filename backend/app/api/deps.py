from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from typing import Generator

from app.infrastructure.settings import settings
from app.infrastructure.database import SessionLocal
from app.models.models import User, Document

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.api_v1_prefix}/auth/login")

def get_db() -> Generator:
    try:
        db = SessionLocal()
        yield db
    finally:
        db.close()

async def get_current_user(
    db: Session = Depends(get_db),
    token: str = Depends(oauth2_scheme)
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        user_id: str = payload.get("sub")
        # Only access tokens may authorise requests; refresh tokens are accepted solely by /auth/refresh
        if user_id is None or payload.get("type") != "access":
            raise credentials_exception
    except JWTError:
        raise credentials_exception
        
    user = db.query(User).filter(User.user_id == user_id).first()
    if user is None:
        raise credentials_exception
    if user.status != "active":
        raise HTTPException(status_code=400, detail="Inactive user")
    return user

async def get_standard_user(current_user: User = Depends(get_current_user)) -> User:
    """User-only routes: administrators are redirected to the admin area in the
    UI and have no business calling these directly."""
    if current_user.role == "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This endpoint is not available to administrators",
        )
    return current_user

async def get_admin_user(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="The user doesn't have enough privileges")
    return current_user

SYSTEM_COMPANY_NAME = "System"

async def get_system_admin_user(current_user: User = Depends(get_admin_user)) -> User:
    """Admin AND belongs to the System company — required for platform-wide user management."""
    if not current_user.company or current_user.company.company_name != SYSTEM_COMPANY_NAME:
        raise HTTPException(status_code=403, detail="Only System company administrators can access this resource")
    return current_user


def require_document_access(db: Session, document_id: str, current_user: User) -> Document:
    """Fetch a document, enforcing company ownership. Admins bypass the ownership check.

    The admin branch is unreachable from the document routes, which are gated by
    get_standard_user; it is retained for any future non-user caller.
    """
    document = db.query(Document).filter(
        Document.document_id == document_id,
        Document.status == "active",
    ).first()
    if not document or (current_user.role != "admin" and document.company_id != current_user.company_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return document
