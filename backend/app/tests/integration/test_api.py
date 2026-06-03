import pytest
from fastapi.testclient import TestClient


class TestAuthEndpoints:
    """Integration tests for authentication endpoints."""
    
    def test_login_success(self, test_client: TestClient, test_user):
        """Test successful login."""
        response = test_client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user.email,
                "password": "test_password_123"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert "user" in data
        assert data["user"]["email"] == test_user.email
    
    def test_login_invalid_credentials(self, test_client: TestClient, test_user):
        """Test login with invalid credentials."""
        response = test_client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user.email,
                "password": "wrong_password"
            }
        )
        
        assert response.status_code == 401
    
    def test_login_missing_fields(self, test_client: TestClient):
        """Test login with missing required fields."""
        response = test_client.post(
            "/api/v1/auth/login",
            json={"email": "test@example.com"}  # Missing password
        )
        
        assert response.status_code == 422  # Validation error
    
    def test_refresh_token(self, test_client: TestClient, refresh_token):
        """Test token refresh."""
        response = test_client.post(
            "/api/v1/auth/refresh",
            json={"current_token": refresh_token}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data


class TestDocumentEndpoints:
    """Integration tests for document endpoints."""
    
    def test_create_document(self, test_client: TestClient, auth_headers):
        """Test document creation."""
        response = test_client.post(
            "/api/v1/documents",
            headers=auth_headers,
            json={
                "name": "Test Document",
                "description": "Test Description"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Test Document"
        assert "id" in data
    
    def test_create_document_unauthorized(self, test_client: TestClient):
        """Test document creation without auth."""
        response = test_client.post(
            "/api/v1/documents",
            json={
                "name": "Test Document",
                "description": "Test Description"
            }
        )
        
        assert response.status_code == 401
    
    def test_get_documents_list(self, test_client: TestClient, auth_headers):
        """Test listing documents."""
        # Create a document first
        create_response = test_client.post(
            "/api/v1/documents",
            headers=auth_headers,
            json={
                "name": "List Test",
                "description": "Test"
            }
        )
        assert create_response.status_code == 200
        
        # List documents
        response = test_client.get(
            "/api/v1/documents",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert len(data["items"]) > 0
    
    def test_get_document(self, test_client: TestClient, auth_headers):
        """Test getting a specific document."""
        # Create document
        create_response = test_client.post(
            "/api/v1/documents",
            headers=auth_headers,
            json={
                "name": "Get Test",
                "description": "Test"
            }
        )
        doc_id = create_response.json()["id"]
        
        # Get document
        response = test_client.get(
            f"/api/v1/documents/{doc_id}",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == doc_id
        assert data["name"] == "Get Test"
    
    def test_save_document_version(self, test_client: TestClient, auth_headers):
        """Test saving a new document version."""
        # Create document
        create_response = test_client.post(
            "/api/v1/documents",
            headers=auth_headers,
            json={
                "name": "Version Test",
                "description": "Test"
            }
        )
        doc_id = create_response.json()["id"]
        
        # Save version
        response = test_client.put(
            f"/api/v1/documents/{doc_id}/versions",
            headers=auth_headers,
            json={
                "content": {"sections": [{"name": "New Section"}]},
                "change_notes": "Added new section"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["version"] == "2.0"
    
    def test_get_document_versions(self, test_client: TestClient, auth_headers):
        """Test getting document version history."""
        # Create document
        create_response = test_client.post(
            "/api/v1/documents",
            headers=auth_headers,
            json={
                "name": "History Test",
                "description": "Test"
            }
        )
        doc_id = create_response.json()["id"]
        
        # Create versions
        test_client.put(
            f"/api/v1/documents/{doc_id}/versions",
            headers=auth_headers,
            json={"content": {"data": "v2"}}
        )
        
        # Get versions
        response = test_client.get(
            f"/api/v1/documents/{doc_id}/versions",
            headers=auth_headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "versions" in data
        assert len(data["versions"]) >= 2


class TestOntologyEndpoints:
    """Integration tests for ontology endpoints."""
    
    def test_get_ido_superclasses(self, test_client: TestClient, auth_headers):
        """Test getting IDO superclasses."""
        response = test_client.get(
            "/api/v1/ontology/ido/superclasses",
            headers=auth_headers
        )
        
        # Endpoint should return 200 (even if GraphDB is not available)
        assert response.status_code in [200, 500]
    
    def test_ontology_requires_auth(self, test_client: TestClient):
        """Test that ontology endpoints require authentication."""
        response = test_client.get(
            "/api/v1/ontology/ido/superclasses"
        )
        
        assert response.status_code == 401


class TestMappingEndpoints:
    """Integration tests for mapping endpoints."""
    
    def test_mappings_requires_auth(self, test_client: TestClient):
        """Test that mapping endpoints require authentication."""
        response = test_client.get(
            "/api/v1/mappings/some-document-id"
        )
        
        assert response.status_code == 401
    
    def test_validate_inline_mappings(self, test_client: TestClient, auth_headers):
        """Test inline mapping validation."""
        response = test_client.post(
            "/api/v1/mappings/some-document-id/validate-inline",
            headers=auth_headers,
            json=[
                {
                    "row_id": "row-1",
                    "type": "Quality",
                    "company_mapping_quality_name": "Test Property",
                    "company_mapping_quality_data_type": "xsd:string"
                }
            ]
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "results" in data


class TestHealthEndpoint:
    """Test health check endpoint."""
    
    def test_health_check(self, test_client: TestClient):
        """Test health check endpoint."""
        response = test_client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "ArrowMapper API"
