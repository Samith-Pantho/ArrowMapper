"""Coverage-focused tests for app/api/routes/review.py — branches (service errors)
not already exercised by app/tests/integration/test_api.py.
"""
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.services.review_service import ReviewService


class TestReviewRoutes:

    def test_get_review_queue_error(self, test_client: TestClient, auth_headers):
        with patch.object(ReviewService, "get_review_queue", side_effect=RuntimeError("db down")):
            response = test_client.get("/api/v1/reviews/queue", headers=auth_headers)

        assert response.status_code == 500
        assert "db down" in response.json()["detail"]
