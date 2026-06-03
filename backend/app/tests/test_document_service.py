import pytest
import json
from sqlalchemy.orm import Session
from datetime import datetime

from app.services.document_service import DocumentService
from app.models.models import Document, DocumentHistory
from app.infrastructure.database import get_db


class TestDocumentService:
    """Test cases for DocumentService."""
    
    @pytest.mark.asyncio
    async def test_create_document(self, test_db: Session, test_user, test_company):
        """Test document creation."""
        success, message, document = await DocumentService.create_document(
            test_db,
            "Test Document",
            "This is a test document",
            test_user.id,
            test_company.id
        )
        
        assert success is True
        assert document is not None
        assert document["name"] == "Test Document"
        assert document["description"] == "This is a test document"
        assert document["status"] == "active"
        assert document["version"] == "1.0"
        
        # Verify document in database
        db_document = test_db.query(Document).filter(
            Document.id == document["id"]
        ).first()
        assert db_document is not None
    
    @pytest.mark.asyncio
    async def test_get_document(self, test_db: Session, test_user, test_company):
        """Test retrieving a document."""
        # Create document
        success, message, created_doc = await DocumentService.create_document(
            test_db, "Get Test", "Description", test_user.id, test_company.id
        )
        
        # Retrieve document
        document = await DocumentService.get_document(
            test_db, created_doc["id"], test_company.id
        )
        
        assert document is not None
        assert document["id"] == created_doc["id"]
        assert document["name"] == "Get Test"
    
    @pytest.mark.asyncio
    async def test_get_documents_list(self, test_db: Session, test_user, test_company):
        """Test listing documents."""
        # Create multiple documents
        for i in range(3):
            await DocumentService.create_document(
                test_db, f"Document {i}", f"Description {i}",
                test_user.id, test_company.id
            )
        
        # List documents
        documents = await DocumentService.get_documents(test_db, test_company.id, 0, 10)
        
        assert len(documents) >= 3
    
    @pytest.mark.asyncio
    async def test_save_document_version(self, test_db: Session, test_user, test_company):
        """Test saving a new document version."""
        # Create document
        success, message, document = await DocumentService.create_document(
            test_db, "Version Test", "Initial", test_user.id, test_company.id
        )
        
        # Save new version
        new_content = {
            "sections": [
                {"name": "Section 1", "content": "Updated content"}
            ]
        }
        
        success, message, version = await DocumentService.save_document_version(
            test_db, document["id"], test_company.id, new_content, test_user.id
        )
        
        assert success is True
        assert version is not None
        assert version["version"] == "2.0"
        
        # Verify version in database
        history = test_db.query(DocumentHistory).filter(
            DocumentHistory.document_id == document["id"],
            DocumentHistory.version_number == "2.0"
        ).first()
        assert history is not None
        assert json.loads(history.content_json) == new_content
    
    @pytest.mark.asyncio
    async def test_document_versioning_chain(self, test_db: Session, test_user, test_company):
        """Test version chain with previous_history_id."""
        # Create document (v1.0)
        success, message, document = await DocumentService.create_document(
            test_db, "Chain Test", "V1", test_user.id, test_company.id
        )
        
        v1_id = document["id"]
        
        # Create v2.0
        success, message, v2 = await DocumentService.save_document_version(
            test_db, v1_id, test_company.id, {"data": "v2"}, test_user.id
        )
        
        # Create v3.0
        success, message, v3 = await DocumentService.save_document_version(
            test_db, v1_id, test_company.id, {"data": "v3"}, test_user.id
        )
        
        # Verify version chain
        v3_history = test_db.query(DocumentHistory).filter(
            DocumentHistory.version_number == "3.0"
        ).first()
        
        v2_history = test_db.query(DocumentHistory).filter(
            DocumentHistory.version_number == "2.0"
        ).first()
        
        assert v3_history.previous_history_id == v2_history.id
        assert v2_history.previous_history_id is not None
    
    @pytest.mark.asyncio
    async def test_get_document_versions(self, test_db: Session, test_user, test_company):
        """Test retrieving document version history."""
        # Create document with versions
        success, message, document = await DocumentService.create_document(
            test_db, "History Test", "Initial", test_user.id, test_company.id
        )
        
        # Create 2 more versions
        await DocumentService.save_document_version(
            test_db, document["id"], test_company.id, {"data": "v2"}, test_user.id
        )
        await DocumentService.save_document_version(
            test_db, document["id"], test_company.id, {"data": "v3"}, test_user.id
        )
        
        # Get versions
        versions = await DocumentService.get_document_versions(
            test_db, document["id"], test_company.id
        )
        
        assert len(versions) == 3
        assert versions[0]["version"] == "1.0"
        assert versions[1]["version"] == "2.0"
        assert versions[2]["version"] == "3.0"
    
    @pytest.mark.asyncio
    async def test_archive_document(self, test_db: Session, test_user, test_company):
        """Test archiving (soft delete) a document."""
        # Create document
        success, message, document = await DocumentService.create_document(
            test_db, "Archive Test", "To be archived", test_user.id, test_company.id
        )
        
        # Archive document
        success, message = await DocumentService.archive_document(
            test_db, document["id"], test_company.id, test_user.id
        )
        
        assert success is True
        
        # Verify archived in database
        db_document = test_db.query(Document).filter(
            Document.id == document["id"]
        ).first()
        
        assert db_document.status == "archived"
    
    @pytest.mark.asyncio
    async def test_company_scoped_access(self, test_db: Session, test_user, test_company):
        """Test that documents are company-scoped."""
        # Create document in company 1
        success, message, document = await DocumentService.create_document(
            test_db, "Company Scoped", "Test", test_user.id, test_company.id
        )
        
        # Try to access with different company ID
        retrieved = await DocumentService.get_document(
            test_db, document["id"], "different-company-id"
        )
        
        assert retrieved is None  # Should not have access
    
    @pytest.mark.asyncio
    async def test_immutable_versions(self, test_db: Session, test_user, test_company):
        """Test that document versions are immutable."""
        # Create document
        success, message, document = await DocumentService.create_document(
            test_db, "Immutable Test", "Initial", test_user.id, test_company.id
        )
        
        # Get v1.0
        v1 = test_db.query(DocumentHistory).filter(
            DocumentHistory.document_id == document["id"],
            DocumentHistory.version_number == "1.0"
        ).first()
        
        original_content = v1.content_json
        
        # Create v2.0
        await DocumentService.save_document_version(
            test_db, document["id"], test_company.id, {"data": "v2"}, test_user.id
        )
        
        # Verify v1.0 content unchanged
        test_db.refresh(v1)
        assert v1.content_json == original_content
