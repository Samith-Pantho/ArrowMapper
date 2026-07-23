import pytest
from pydantic import ValidationError

from app.schemas.schemas import (
    LoginRequest, SignupRequest, DocumentCreate, MappingsSaveRequest,
    QualityMapping, TokenResponse, UserResponse,
)


class TestAuthSchemas:
    """LoginRequest / SignupRequest / TokenResponse validation"""

    def test_login_request_valid(self):
        req = LoginRequest(email="user@example.com", password="secret")
        assert req.email == "user@example.com"
        assert req.password == "secret"

    def test_login_request_invalid_email(self):
        with pytest.raises(ValidationError):
            LoginRequest(email="not-an-email", password="secret")

    def test_signup_request_valid(self):
        req = SignupRequest(
            email="user@example.com", password="secret",
            full_name="New User", company_id="company-1",
        )
        assert req.company_id == "company-1"

    def test_signup_request_missing_company(self):
        with pytest.raises(ValidationError):
            SignupRequest(email="user@example.com", password="secret", full_name="New User")

    def test_token_response_structure(self):
        user = UserResponse(
            user_id="u1", email="user@example.com", full_name="New User",
            company_id="c1", company_name="Acme", role="user",
        )
        token = TokenResponse(access_token="a.b.c", refresh_token="d.e.f", expires_in=3600, user=user)

        assert token.token_type == "Bearer"
        assert token.access_token == "a.b.c"
        assert token.refresh_token == "d.e.f"
        assert token.expires_in == 3600
        assert token.user.email == "user@example.com"


class TestDocumentSchemas:
    """DocumentCreate validation"""

    def test_document_create_valid(self):
        doc = DocumentCreate(document_name="My Document")
        assert doc.document_name == "My Document"


class TestMappingSchemas:
    """MappingsSaveRequest / QualityMapping validation"""

    def test_mapping_save_request_defaults(self):
        req = MappingsSaveRequest()
        assert req.quality_mappings == []
        assert req.potential_mappings == []

    def test_quality_mapping_optional_fields(self):
        mapping = QualityMapping(pca_rdl_quality_id="q1", company_mapping_quality_name="pressure")

        assert mapping.company_mapping_quality_uri is None
        assert mapping.company_mapping_quality_data_type is None
        assert mapping.company_mapping_quality_unit_type is None
