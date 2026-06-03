import uuid
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List, Dict, Any, Optional

from app.models.models import Document, DocumentHistory


class SectionService:
    """
    Section management operating on DocumentHistory.content_json.
    Sections are stored under the "sections" key in content_json.
    The initial document version uses "Ontologydata"; both keys are handled on read.
    """

    @classmethod
    def _get_latest_history(cls, db: Session, document_id: str) -> Optional[DocumentHistory]:
        return (
            db.query(DocumentHistory)
            .filter(DocumentHistory.document_id == document_id)
            .order_by(desc(DocumentHistory.create_dt))
            .first()
        )

    @classmethod
    def _extract_sections(cls, content_json: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Return sections list regardless of which key was used when the document was first created."""
        sections = content_json.get("sections")
        if sections is None:
            # Fall back to legacy key used by create_document initial version
            sections = content_json.get("Ontologydata", [])
        return sections if isinstance(sections, list) else []

    @classmethod
    def get_sections(cls, db: Session, document_id: str) -> List[Dict[str, Any]]:
        """Return sections from the latest document version."""
        history = cls._get_latest_history(db, document_id)
        if not history:
            return []
        return cls._extract_sections(history.content_json or {})

    @classmethod
    def update_section(cls, db: Session, document_id: str, section_id: str, data: dict) -> bool:
        """
        Update a single section by id within the latest DocumentHistory content_json.
        Patches only the keys present in `data`; preserves all other section fields.
        If no section with section_id exists, appends it as a new section.
        """
        history = cls._get_latest_history(db, document_id)
        if not history:
            return False

        content = dict(history.content_json or {})
        sections = cls._extract_sections(content)

        matched = False
        updated_sections = []
        for section in sections:
            if section.get("id") == section_id:
                updated_sections.append({**section, **data, "id": section_id})
                matched = True
            else:
                updated_sections.append(section)

        if not matched:
            # New section — ensure it carries the provided id
            updated_sections.append({**data, "id": section_id})

        # Write back under the canonical "sections" key; drop the legacy "Ontologydata" key
        content.pop("Ontologydata", None)
        content["sections"] = updated_sections

        history.content_json = content
        db.add(history)
        db.commit()
        return True
