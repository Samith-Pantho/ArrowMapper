from sqlalchemy.orm import Session
import logging
from datetime import timedelta
from typing import Optional, Tuple

from app.models.models import User, Company, AuditLog
from app.shared.auth_utils import hash_password, verify_password, generate_tokens
from app.shared.time_utils import utcnow
from app.infrastructure.settings import settings

logger = logging.getLogger(__name__)


class AuthService:
    """Service for user authentication and token management."""
    
    @staticmethod
    def authenticate_user(db: Session, email: str, password: str, ip_address: str) -> Optional[Tuple[User, dict]]:
        """Authenticate user with email and password."""
        # Find user first so a failed-attempt audit entry can reference a real user_id
        # instead of a sentinel string that violates AuditLog.user_id's foreign key.
        user = db.query(User).filter(User.email == email).first()

        # Check rate limiting (thresholds come from environment variables:
        # RATE_LIMIT_ENABLED, RATE_LIMIT_REQUESTS, RATE_LIMIT_WINDOW_SECONDS)
        if settings.rate_limit_enabled:
            recent_attempts = db.query(AuditLog).filter(
                AuditLog.action_type == "USER_LOGIN",
                AuditLog.log_type == "error",
                AuditLog.ip_address == ip_address,
                AuditLog.create_dt >= utcnow() - timedelta(seconds=settings.rate_limit_window_seconds)
            ).count()

            if recent_attempts >= settings.rate_limit_requests:
                window_minutes = settings.rate_limit_window_seconds // 60
                logger.warning(f"Rate limit exceeded for IP: {ip_address}")
                return None, {
                    "error": "rate_limited",
                    "message": f"Too many login attempts. Try again in {window_minutes} minutes.",
                    "user_id": user.user_id if user else None,
                }

        if not user or not verify_password(password, user.password_hash):
            logger.warning(f"Failed login attempt for {email}")
            return None, {
                "error": "invalid_credentials",
                "message": "Incorrect email or password.",
                "user_id": user.user_id if user else None,
            }

        if user.status != "active":
            logger.warning(f"Login attempt for inactive user: {email}")
            return None, {
                "error": "inactive_user",
                "message": "User account is inactive.",
                "user_id": user.user_id,
            }

        # Update last login
        user.last_login = utcnow()
        db.commit()
        # Generate tokens
        tokens = generate_tokens(user.user_id, user.company_id, user.role)
        
        return user, tokens
    
    @staticmethod
    def refresh_access_token(db: Session, refresh_token: str) -> Optional[dict]:
        """Generate a new access token from a refresh token."""
        from app.shared.auth_utils import decode_token
        
        payload = decode_token(refresh_token)
        
        if not payload or payload.get("type") != "refresh":
            return None
        
        user_id = payload.get("sub")
        
        user = db.query(User).filter(User.user_id == user_id).first()
        if not user or user.status != "active":
            return None
        
        tokens = generate_tokens(user.user_id, user.company_id, user.role)
        return tokens
    
    @staticmethod
    def create_user(
        db: Session,
        email: str,
        password: str,
        company_id: str,
        full_name: Optional[str] = None,
        role: str = "user"
    ) -> Tuple[Optional[User], Optional[str]]:
        """Create a new user."""
        # Check if user exists
        existing = db.query(User).filter(User.email == email).first()
        if existing:
            return None, "User with this email already exists"
        
        # Check if company exists
        company = db.query(Company).filter(Company.company_id == company_id).first()
        if not company:
            return None, "Company not found"
        
        # Create user
        user = User(
            email=email,
            password_hash=hash_password(password),
            company_id=company_id,
            full_name=full_name,
            role=role
        )
        
        db.add(user)
        db.commit()
        db.refresh(user)
        
        logger.info(f"New user created: {email}")
        return user, None

    @staticmethod
    def get_user_by_id(db: Session, user_id: str) -> Optional[User]:
        """Get user by ID."""
        return db.query(User).filter(User.user_id == user_id).first()
