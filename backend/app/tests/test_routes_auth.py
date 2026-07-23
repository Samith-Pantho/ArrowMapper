"""Coverage-focused tests for app/api/routes/auth.py — branches (internal errors,
refresh-token edge cases) not already exercised by app/tests/integration/test_api.py.
"""
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.services.auth_service import AuthService


class TestAuthRoutes:
    def test_login_internal_error(self, test_client: TestClient, test_user):
        with patch.object(AuthService, "authenticate_user", side_effect=Exception("boom")):
            response = test_client.post(
                "/api/v1/auth/login",
                json={"email": test_user.email, "password": "test_password_123"},
            )

        assert response.status_code == 500
        assert response.json()["detail"] == "Internal server error"

    def test_signup_internal_error(self, test_client: TestClient, test_company):
        with patch.object(AuthService, "create_user", side_effect=Exception("boom")):
            response = test_client.post(
                "/api/v1/auth/signup",
                json={
                    "email": "signup-error@example.com",
                    "password": "secret123",
                    "full_name": "Err User",
                    "company_id": test_company.company_id,
                },
            )

        assert response.status_code == 500
        assert response.json()["detail"] == "Internal server error"

    def test_refresh_invalid_token_type(self, test_client: TestClient, access_token):
        """Passing an access token (not a refresh token) fails AuthService's type
        check, so refresh_access_token returns None -> 401 'Invalid refresh token'."""
        response = test_client.post(
            "/api/v1/auth/refresh",
            json={"current_token": access_token},
        )

        assert response.status_code == 401
        assert response.json()["detail"] == "Invalid refresh token"

    def test_refresh_user_not_found(self, test_client: TestClient, refresh_token):
        """AuthService.refresh_access_token succeeds (real, valid refresh token) but
        the route's secondary lookup (AuthService.get_user_by_id) is mocked to miss,
        exercising the route's own 'User not found' branch."""
        with patch.object(AuthService, "get_user_by_id", return_value=None):
            response = test_client.post(
                "/api/v1/auth/refresh",
                json={"current_token": refresh_token},
            )

        assert response.status_code == 401
        assert response.json()["detail"] == "User not found"

    def test_refresh_internal_error(self, test_client: TestClient, refresh_token):
        with patch.object(AuthService, "refresh_access_token", side_effect=Exception("boom")):
            response = test_client.post(
                "/api/v1/auth/refresh",
                json={"current_token": refresh_token},
            )

        assert response.status_code == 500
        assert response.json()["detail"] == "Internal server error"
