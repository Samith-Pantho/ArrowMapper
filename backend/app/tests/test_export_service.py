from sqlalchemy.orm import Session

from app.services.export_service import ExportService
from app.models.models import DocumentHistory

CREATE_BY = "test-user"
COMPANY_ID = "test-company"
DOCUMENT_ID = "test-document"


def _make_history(db: Session, content_json: dict, version: str = "1.0") -> DocumentHistory:
    history = DocumentHistory(
        document_id=DOCUMENT_ID, company_id=COMPANY_ID, document_version=version,
        content_json=content_json, create_by=CREATE_BY,
    )
    db.add(history)
    db.commit()
    db.refresh(history)
    return history


class TestExportSemanticContract:
    """ExportService.export_semantic_contract"""

    def test_export_semantic_contract_success(self, test_db: Session):
        content = {"Title": "Doc", "Version": "1.0", "Ontologydata": []}
        history = _make_history(test_db, content, version="1.0")

        result = ExportService.export_semantic_contract(test_db, history.document_history_id)

        assert result is not None
        assert result["data"] == content

    def test_export_semantic_contract_structure(self, test_db: Session):
        history = _make_history(test_db, {"Title": "Doc"}, version="1.0")

        result = ExportService.export_semantic_contract(test_db, history.document_history_id)

        assert result["semantic_contract_version"] == "1.0"
        assert result["ontology_references"] == {"ido": "23726-3", "pca_rdl": "15926-14"}
        assert "data" in result

    def test_export_semantic_contract_includes_qualities(self, test_db: Session):
        content = {
            "Ontologydata": [{
                "PCA_RDL_Class": "Centrifugal Pump",
                "Mapped_Data": {"Quality": [{"pca_rdl_quality_name": "pressure"}], "Potential": []},
            }]
        }
        history = _make_history(test_db, content, version="1.0")

        result = ExportService.export_semantic_contract(test_db, history.document_history_id)

        assert result["data"]["Ontologydata"][0]["Mapped_Data"]["Quality"] == [{"pca_rdl_quality_name": "pressure"}]

    def test_export_semantic_contract_includes_activities(self, test_db: Session):
        content = {
            "Ontologydata": [{
                "PCA_RDL_Class": "Centrifugal Pump",
                "Mapped_Data": {"Quality": [], "Potential": [{"pca_rdl_function_name": "Pumping"}]},
            }]
        }
        history = _make_history(test_db, content, version="1.0")

        result = ExportService.export_semantic_contract(test_db, history.document_history_id)

        assert result["data"]["Ontologydata"][0]["Mapped_Data"]["Potential"] == [{"pca_rdl_function_name": "Pumping"}]

    def test_export_semantic_contract_not_found(self, test_db: Session):
        result = ExportService.export_semantic_contract(test_db, "nonexistent-version")

        assert result is None
