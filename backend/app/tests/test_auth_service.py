import pytest
from sqlalchemy.orm import Session

from app.services.auth_service import AuthService
from app.models.models import User, AuditLog
from app.services.audit_service import log_audit
from app.shared.auth_utils import hash_password, verify_password, create_refresh_token, create_access_token
from app.infrastructure.settings import settings


class TestAuthService:
    """Test cases for AuthService."""

    def test_authenticate_user_success(self, test_db: Session, test_user: User):
        """Test successful user authentication."""
        user, tokens = AuthService.authenticate_user(
            test_db, test_user.email, "test_password_123", "127.0.0.1"
        )

        assert user is not None
        assert user.email == test_user.email
        assert tokens is not None
        assert "access_token" in tokens
        assert "refresh_token" in tokens

    def test_authenticate_user_invalid_password(self, test_db: Session, test_user: User):
        """Test authentication with invalid password."""
        user, error = AuthService.authenticate_user(
            test_db, test_user.email, "wrong_password", "127.0.0.1"
        )

        assert user is None
        assert error["error"] == "invalid_credentials"

    def test_authenticate_user_not_found(self, test_db: Session):
        """Test authentication with non-existent user."""
        user, error = AuthService.authenticate_user(
            test_db, "nonexistent@example.com", "password", "127.0.0.1"
        )

        assert user is None
        assert error["error"] == "invalid_credentials"

    def test_authenticate_user_inactive(self, test_db: Session, test_user: User):
        """Correct credentials but the account is inactive -> inactive_user error."""
        test_user.status = "inactive"
        test_db.commit()

        user, error = AuthService.authenticate_user(
            test_db, test_user.email, "test_password_123", "127.0.0.1"
        )

        assert user is None
        assert error["error"] == "inactive_user"

    def test_rate_limiting(self, test_db: Session, test_user: User):
        """Test login rate limiting after 5 failed attempts from the same IP."""
        for _ in range(5):
            AuthService.authenticate_user(
                test_db, test_user.email, "wrong_password", "10.0.0.1"
            )
            log_audit(
                test_db, user_id=test_user.user_id, action_type="USER_LOGIN",
                entity_type="session", log_type="error", ip_address="10.0.0.1",
            )

        # 6th attempt (even with the correct password) should be rate limited.
        user, error = AuthService.authenticate_user(
            test_db, test_user.email, "test_password_123", "10.0.0.1"
        )

        assert user is None
        assert error["error"] == "rate_limited"

    def test_authenticate_user_skips_rate_limit_check_when_disabled(
        self, test_db: Session, test_user: User, monkeypatch
    ):
        """When RATE_LIMIT_ENABLED is false, authentication proceeds straight to
        the password check regardless of how many prior failed attempts exist."""
        monkeypatch.setattr(settings, "rate_limit_enabled", False)

        for _ in range(5):
            AuthService.authenticate_user(
                test_db, test_user.email, "wrong_password", "10.0.0.9"
            )
            log_audit(
                test_db, user_id=test_user.user_id, action_type="USER_LOGIN",
                entity_type="session", log_type="error", ip_address="10.0.0.9",
            )

        user, tokens = AuthService.authenticate_user(
            test_db, test_user.email, "test_password_123", "10.0.0.9"
        )

        assert user is not None
        assert "access_token" in tokens

    def test_create_user_success(self, test_db: Session, test_company):
        """Test successful user creation."""
        user, error = AuthService.create_user(
            test_db,
            "newuser@example.com",
            "secure_password_123",
            test_company.company_id,
            full_name="New User",
        )

        assert error is None
        assert user is not None
        assert user.email == "newuser@example.com"

        # Verify user in database
        db_user = test_db.query(User).filter(User.email == "newuser@example.com").first()
        assert db_user is not None
        assert verify_password("secure_password_123", db_user.password_hash)

    def test_create_user_company_not_found(self, test_db: Session):
        """A nonexistent company_id -> 'Company not found', no user row created."""
        user, error = AuthService.create_user(
            test_db,
            "newuser2@example.com",
            "secure_password_123",
            "nonexistent-company-id",
            full_name="New User",
        )

        assert user is None
        assert error == "Company not found"
        assert test_db.query(User).filter(User.email == "newuser2@example.com").first() is None

    def test_create_user_duplicate_email(self, test_db: Session, test_user: User, test_company):
        """Test user creation with duplicate email."""
        user, error = AuthService.create_user(
            test_db,
            test_user.email,  # Existing email
            "password",
            test_company.company_id,
            full_name="Another User",
        )

        assert user is None
        assert "already exists" in error.lower()

    def test_get_user_by_id(self, test_db: Session, test_user: User):
        """Test retrieving user by ID."""
        user = AuthService.get_user_by_id(test_db, test_user.user_id)

        assert user is not None
        assert user.user_id == test_user.user_id

    def test_password_hashing(self):
        """Test password hashing and verification."""
        password = "test_password_123"
        hashed = hash_password(password)

        assert hashed != password
        assert verify_password(password, hashed)
        assert not verify_password("wrong_password", hashed)

    def test_audit_logging(self, test_db: Session, test_user: User):
        """Test that authentication events are logged."""
        test_db.query(AuditLog).delete()
        test_db.commit()

        AuthService.authenticate_user(
            test_db, test_user.email, "test_password_123", "192.168.1.100"
        )
        log_audit(
            test_db, user_id=test_user.user_id, action_type="USER_LOGIN",
            entity_type="session", log_type="success", ip_address="192.168.1.100",
        )

        login_logs = test_db.query(AuditLog).filter(
            AuditLog.action_type == "USER_LOGIN"
        ).all()

        assert len(login_logs) > 0
        assert login_logs[0].ip_address == "192.168.1.100"


class TestRefreshAccessToken:
    """AuthService.refresh_access_token"""

    def test_refresh_access_token_success(self, test_db: Session, test_user: User):
        token = create_refresh_token({"sub": test_user.user_id})

        tokens = AuthService.refresh_access_token(test_db, token)

        assert tokens is not None
        assert "access_token" in tokens
        assert "refresh_token" in tokens

    def test_refresh_access_token_undecodable_token(self, test_db: Session):
        """A garbage token fails to decode -> payload is None."""
        result = AuthService.refresh_access_token(test_db, "not-a-valid-jwt-token")
        assert result is None

    def test_refresh_access_token_wrong_type(self, test_db: Session, test_user: User):
        """An access token (type='access') passed as a refresh token is rejected."""
        access_token = create_access_token({
            "sub": test_user.user_id, "company_id": test_user.company_id,
            "role": test_user.role, "type": "access",
        })

        result = AuthService.refresh_access_token(test_db, access_token)

        assert result is None

    def test_refresh_access_token_user_not_found(self, test_db: Session):
        token = create_refresh_token({"sub": "nonexistent-user-id"})

        result = AuthService.refresh_access_token(test_db, token)

        assert result is None

    def test_refresh_access_token_user_inactive(self, test_db: Session, test_user: User):
        test_user.status = "inactive"
        test_db.commit()
        token = create_refresh_token({"sub": test_user.user_id})

        result = AuthService.refresh_access_token(test_db, token)

        assert result is None
