from datetime import timedelta

from jose import jwt

from app.shared.auth_utils import (
    hash_password, verify_password, create_access_token, create_refresh_token,
    decode_token, generate_tokens,
)
from app.infrastructure.settings import settings
from app.shared.time_utils import utcnow, utcfromtimestamp


class TestPasswordHashing:
    """auth_utils.hash_password / verify_password"""

    def test_hash_password_returns_bcrypt(self):
        hashed = hash_password("my_password")
        assert hashed.startswith("$2b$")

    def test_hash_password_different_hashes(self):
        first = hash_password("my_password")
        second = hash_password("my_password")
        assert first != second

    def test_verify_password_correct(self):
        hashed = hash_password("my_password")
        assert verify_password("my_password", hashed) is True

    def test_verify_password_incorrect(self):
        hashed = hash_password("my_password")
        assert verify_password("wrong_password", hashed) is False


class TestTokenCreationAndDecoding:
    """auth_utils.create_access_token / create_refresh_token / decode_token"""

    def test_create_access_token_default_expiry(self):
        token = create_access_token({"sub": "user-1"})
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])

        expected = utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        actual = utcfromtimestamp(payload["exp"])
        assert abs((actual - expected).total_seconds()) < 5

    def test_create_access_token_custom_expiry(self):
        token = create_access_token({"sub": "user-1"}, expires_delta=timedelta(minutes=5))
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])

        expected = utcnow() + timedelta(minutes=5)
        actual = utcfromtimestamp(payload["exp"])
        assert abs((actual - expected).total_seconds()) < 5

    def test_create_access_token_contains_data(self):
        token = create_access_token({"sub": "user-1", "foo": "bar"})
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])

        assert payload["sub"] == "user-1"
        assert payload["foo"] == "bar"
        assert payload["type"] == "access"

    def test_create_refresh_token_contains_type(self):
        token = create_refresh_token({"sub": "user-1"})
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])

        assert payload["type"] == "refresh"

    def test_create_refresh_token_expiry(self):
        token = create_refresh_token({"sub": "user-1"})
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])

        expected = utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        actual = utcfromtimestamp(payload["exp"])
        assert abs((actual - expected).total_seconds()) < 5

    def test_decode_token_valid(self):
        token = create_access_token({"sub": "user-1"})

        payload = decode_token(token)

        assert payload is not None
        assert payload["sub"] == "user-1"

    def test_decode_token_expired(self):
        token = create_access_token({"sub": "user-1"}, expires_delta=timedelta(seconds=-10))

        payload = decode_token(token)

        assert payload is None

    def test_decode_token_invalid(self):
        payload = decode_token("garbage.not.a.jwt")
        assert payload is None


class TestGenerateTokens:
    """auth_utils.generate_tokens"""

    def test_generate_tokens_structure(self):
        tokens = generate_tokens("user-1", "company-1", "admin")

        assert set(tokens.keys()) == {"access_token", "refresh_token", "token_type", "expires_in", "refresh_expires_in"}
        assert tokens["token_type"] == "Bearer"
        assert tokens["expires_in"] == settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        assert tokens["refresh_expires_in"] == settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400

    def test_generate_tokens_correct_claims(self):
        tokens = generate_tokens("user-1", "company-1", "admin")

        payload = jwt.decode(tokens["access_token"], settings.SECRET_KEY, algorithms=[settings.ALGORITHM])

        assert payload["sub"] == "user-1"
        assert payload["company_id"] == "company-1"
        assert payload["role"] == "admin"
        assert payload["type"] == "access"
