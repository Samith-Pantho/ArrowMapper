from sqlalchemy.orm import Session

from app.services.section_service import SectionService
from app.models.models import DocumentHistory

CREATE_BY = "test-user"
COMPANY_ID = "test-company"
DOCUMENT_ID = "test-document"


def _make_history(db: Session, content_json: dict, document_id: str = DOCUMENT_ID, version: str = "1.0") -> DocumentHistory:
    history = DocumentHistory(
        document_id=document_id, company_id=COMPANY_ID, document_version=version,
        content_json=content_json, create_by=CREATE_BY,
    )
    db.add(history)
    db.commit()
    db.refresh(history)
    return history


class TestGetSections:
    """SectionService.get_sections"""

    def test_get_sections_success(self, test_db: Session):
        sections = [{"id": "s1", "pcaClass": {"pcaUri": "http://x/1", "pcaName": "Pump"}}]
        _make_history(test_db, {"sections": sections})

        result = SectionService.get_sections(test_db, DOCUMENT_ID)

        assert result == sections

    def test_get_sections_empty_content(self, test_db: Session):
        _make_history(test_db, {})

        result = SectionService.get_sections(test_db, DOCUMENT_ID)

        assert result == []

    def test_get_sections_no_document(self, test_db: Session):
        result = SectionService.get_sections(test_db, "nonexistent-document")

        assert result == []

    def test_get_sections_extracts_correct_fields(self, test_db: Session):
        """The initial document version stores sections under the legacy 'Ontologydata'
        key — get_sections must fall back to it when 'sections' is absent."""
        legacy_sections = [{"id": "s1", "PCA_RDL_Class": "Centrifugal Pump"}]
        _make_history(test_db, {"Title": "Doc", "Ontologydata": legacy_sections})

        result = SectionService.get_sections(test_db, DOCUMENT_ID)

        assert result == legacy_sections


class TestUpdateSection:
    """SectionService.update_section"""

    def test_update_section_success(self, test_db: Session):
        _make_history(test_db, {"sections": [{"id": "s1", "name": "Original", "other": "keep-me"}]})

        success = SectionService.update_section(test_db, DOCUMENT_ID, "s1", {"name": "Updated"})

        assert success is True
        sections = SectionService.get_sections(test_db, DOCUMENT_ID)
        assert sections[0]["name"] == "Updated"
        assert sections[0]["other"] == "keep-me"

    def test_update_section_not_found(self, test_db: Session):
        """No section with a document but an unmatched section_id: update_section only
        returns False when the document itself has no history — an unmatched section_id
        is appended as a new section instead of failing."""
        _make_history(test_db, {"sections": [{"id": "s1", "name": "Existing"}]})

        success = SectionService.update_section(test_db, DOCUMENT_ID, "s-missing", {"name": "New"})

        assert success is True
        sections = SectionService.get_sections(test_db, DOCUMENT_ID)
        assert {s["id"] for s in sections} == {"s1", "s-missing"}

        no_document_success = SectionService.update_section(test_db, "nonexistent-document", "s1", {"name": "New"})
        assert no_document_success is False
