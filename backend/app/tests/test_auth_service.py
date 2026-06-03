import pytest
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.services.auth_service import AuthService
from app.models.models import User, AuditLog
from app.shared.auth_utils import hash_password, verify_password


class TestAuthService:
    """Test cases for AuthService."""
    
    @pytest.mark.asyncio
    async def test_authenticate_user_success(self, test_db: Session, test_user: User):
        """Test successful user authentication."""
        success, message, tokens, user_data = await AuthService.authenticate_user(
            test_db, test_user.email, "test_password_123", "127.0.0.1"
        )
        
        assert success is True
        assert message == "User authenticated successfully"
        assert tokens is not None
        assert "access_token" in tokens
        assert "refresh_token" in tokens
        assert user_data is not None
        assert user_data["email"] == test_user.email
    
    @pytest.mark.asyncio
    async def test_authenticate_user_invalid_password(self, test_db: Session, test_user: User):
        """Test authentication with invalid password."""
        success, message, tokens, user_data = await AuthService.authenticate_user(
            test_db, test_user.email, "wrong_password", "127.0.0.1"
        )
        
        assert success is False
        assert "Invalid credentials" in message or "Rate limit" in message
    
    @pytest.mark.asyncio
    async def test_authenticate_user_not_found(self, test_db: Session):
        """Test authentication with non-existent user."""
        success, message, tokens, user_data = await AuthService.authenticate_user(
            test_db, "nonexistent@example.com", "password", "127.0.0.1"
        )
        
        assert success is False
        assert "Invalid credentials" in message
    
    @pytest.mark.asyncio
    async def test_rate_limiting(self, test_db: Session, test_user: User):
        """Test login rate limiting."""
        # Make 5 failed attempts
        for i in range(5):
            await AuthService.authenticate_user(
                test_db, test_user.email, "wrong_password", "127.0.0.1"
            )
        
        # 6th attempt should be rate limited
        success, message, tokens, user_data = await AuthService.authenticate_user(
            test_db, test_user.email, "test_password_123", "127.0.0.1"
        )
        
        assert success is False
        assert "Rate limit exceeded" in message
    
    @pytest.mark.asyncio
    async def test_create_user_success(self, test_db: Session, test_company):
        """Test successful user creation."""
        success, message, user_data = await AuthService.create_user(
            test_db, 
            "newuser@example.com",
            "NewUser",
            "LastName",
            "secure_password_123",
            test_company.id
        )
        
        assert success is True
        assert user_data is not None
        assert user_data["email"] == "newuser@example.com"
        
        # Verify user in database
        user = test_db.query(User).filter(User.email == "newuser@example.com").first()
        assert user is not None
        assert verify_password("secure_password_123", user.password_hash)
    
    @pytest.mark.asyncio
    async def test_create_user_duplicate_email(self, test_db: Session, test_user: User, test_company):
        """Test user creation with duplicate email."""
        success, message, user_data = await AuthService.create_user(
            test_db,
            test_user.email,  # Existing email
            "Another",
            "User",
            "password",
            test_company.id
        )
        
        assert success is False
        assert "already exists" in message.lower() or "email" in message.lower()
    
    @pytest.mark.asyncio
    async def test_get_user_by_email(self, test_db: Session, test_user: User):
        """Test retrieving user by email."""
        user = AuthService.get_user_by_email(test_db, test_user.email)
        
        assert user is not None
        assert user.email == test_user.email
    
    @pytest.mark.asyncio
    async def test_get_user_by_id(self, test_db: Session, test_user: User):
        """Test retrieving user by ID."""
        user = AuthService.get_user_by_id(test_db, test_user.id)
        
        assert user is not None
        assert user.id == test_user.id
    
    @pytest.mark.asyncio
    async def test_password_hashing(self):
        """Test password hashing and verification."""
        password = "test_password_123"
        hashed = hash_password(password)
        
        assert hashed != password
        assert verify_password(password, hashed)
        assert not verify_password("wrong_password", hashed)
    
    @pytest.mark.asyncio
    async def test_audit_logging(self, test_db: Session, test_user: User):
        """Test that authentication events are logged."""
        # Clear existing logs
        test_db.query(AuditLog).delete()
        test_db.commit()
        
        # Successful login
        await AuthService.authenticate_user(
            test_db, test_user.email, "test_password_123", "192.168.1.100"
        )
        
        # Check audit log
        login_logs = test_db.query(AuditLog).filter(
            AuditLog.action_type == "LOGIN_SUCCESS"
        ).all()
        
        assert len(login_logs) > 0
        assert login_logs[0].ip_address == "192.168.1.100"
