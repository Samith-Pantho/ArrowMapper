from fastapi import APIRouter, Depends, HTTPException, status, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.infrastructure.database import get_db
from app.schemas.schemas import LoginRequest, SignupRequest, TokenResponse, UserResponse
from app.services.auth_service import AuthService
from app.services.audit_service import log_audit
from app.api.deps import get_current_user
from app.models.models import User, Company


class RefreshRequest(BaseModel):
    current_token: str

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
async def login(req: Request, body: LoginRequest, db: Session = Depends(get_db)):
    try:
        ip_address = req.client.host if req.client else None

        user, tokens_or_error = AuthService.authenticate_user(
            db, body.email, body.password, ip_address
        )
        
        if not user:
            log_audit(
                db,
                user_id=tokens_or_error.get("user_id"),
                action_type="USER_LOGIN",
                entity_type="session",
                log_type="error",
                details={"error": tokens_or_error.get("message", "Incorrect email or password.")},
                ip_address=ip_address,
            )
            status_code = (
                status.HTTP_429_TOO_MANY_REQUESTS
                if tokens_or_error.get("error") == "rate_limited"
                else status.HTTP_401_UNAUTHORIZED
            )
            raise HTTPException(
                status_code=status_code,
                detail=tokens_or_error.get("message", "Incorrect email or password.")
            )

        user_response = UserResponse(
            user_id=user.user_id,
            email=user.email,
            full_name=user.full_name,
            company_id=user.company_id,
            company_name=user.company.company_name if user.company else "",
            role=user.role
        )
        log_audit(
            db,
            user_id=user.user_id,
            action_type="USER_LOGIN",
            entity_type="session",
            log_type="success",
            details={},
            ip_address=ip_address,
        )
        return TokenResponse(
            access_token=tokens_or_error["access_token"],
            refresh_token=tokens_or_error["refresh_token"],
            expires_in=3600, # default access token expiry in seconds
            user=user_response
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post("/signup", response_model=TokenResponse)
async def signup(request: Request, body: SignupRequest, db: Session = Depends(get_db)):
    """Register a new user with default role 'user'."""
    ip = request.client.host if request.client else None
    try:
        user, error = AuthService.create_user(
            db,
            email=body.email,
            password=body.password,
            company_id=body.company_id,
            full_name=body.full_name,
            role="user"
        )

        if error:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error
            )

        log_audit(db, user_id=user.user_id, action_type="USER_CREATE",
                  entity_type="user", log_type="success", entity_id=user.user_id,
                  details={"email": user.email}, ip_address=ip)

        # Auto-login after signup
        from app.shared.auth_utils import generate_tokens
        tokens = generate_tokens(user.user_id, user.company_id, user.role)

        user_response = UserResponse(
            user_id=user.user_id,
            email=user.email,
            full_name=user.full_name,
            company_id=user.company_id,
            company_name=user.company.company_name if user.company else "",
            role=user.role
        )
        
        return TokenResponse(
            access_token=tokens["access_token"],
            refresh_token=tokens["refresh_token"],
            expires_in=3600,
            user=user_response
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/companies")
async def list_companies_for_signup(db: Session = Depends(get_db)):
    """Public endpoint to list companies for the signup dropdown."""
    companies = db.query(Company).filter(Company.status == "active").all()
    return [{"company_id": c.company_id, "company_name": c.company_name} for c in companies]


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    body: RefreshRequest,
    db: Session = Depends(get_db)
):
    try:
        tokens = AuthService.refresh_access_token(
            db, body.current_token
        )

        if not tokens:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token"
            )

        # Decode user from token or query it
        from app.shared.auth_utils import decode_token
        payload = decode_token(body.current_token)
        user_id = payload.get("sub")
        user = AuthService.get_user_by_id(db, user_id)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )
            
        user_response = UserResponse(
            user_id=user.user_id,
            email=user.email,
            full_name=user.full_name,
            company_id=user.company_id,
            company_name=user.company.company_name if user.company else "",
            role=user.role
        )
        
        return TokenResponse(
            access_token=tokens["access_token"],
            refresh_token=tokens["refresh_token"],
            expires_in=3600,
            user=user_response
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.post("/logout")
async def logout(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Logout endpoint."""
    ip = request.client.host if request.client else None
    log_audit(db, user_id=current_user.user_id, action_type="USER_LOGOUT",
              entity_type="session", log_type="success", ip_address=ip)
    return {"message": "Successfully logged out"}


@router.get("/me")
async def get_me(
    current_user: User = Depends(get_current_user)
):
    """Get current user profile."""
    return {
        "user_id": current_user.user_id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "role": current_user.role,
        "company_id": current_user.company_id
    }

