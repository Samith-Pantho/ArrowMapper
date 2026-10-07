from datetime import timedelta

import pytest
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.services.document_service import DocumentService, StaleDocumentVersion
from app.models.models import Document, DocumentHistory, Company, User
from app.shared.time_utils import utcnow


class TestDocumentService:
    """Test cases for DocumentService."""

    def test_create_document(self, test_db: Session, test_user, test_company):
        """Test document creation."""
        document = DocumentService.create_document(
            test_db, "Test Document", test_company.company_id, test_user.user_id
        )

        assert document is not None
        assert document["document_name"] == "Test Document"
        assert document["status"] == "active"
        assert document["current_version"] == "1.0"

        db_document = test_db.query(Document).filter(
            Document.document_id == document["document_id"]
        ).first()
        assert db_document is not None

    def test_get_document(self, test_db: Session, test_user, test_company):
        """Test retrieving a document."""
        created_doc = DocumentService.create_document(
            test_db, "Get Test", test_company.company_id, test_user.user_id
        )

        document = DocumentService.get_document(test_db, created_doc["document_id"])

        assert document is not None
        assert document["document_id"] == created_doc["document_id"]
        assert document["document_name"] == "Get Test"

    def test_get_documents_list(self, test_db: Session, test_user, test_company):
        """Test listing documents."""
        for i in range(3):
            DocumentService.create_document(
                test_db, f"Document {i}", test_company.company_id, test_user.user_id
            )

        result = DocumentService.get_documents(test_db, test_company.company_id, 0, 10)

        assert result["total"] >= 3
        assert len(result["documents"]) >= 3

    def test_save_document_version(self, test_db: Session, test_user, test_company):
        """Test saving a new document version."""
        document = DocumentService.create_document(
            test_db, "Version Test", test_company.company_id, test_user.user_id
        )

        version = DocumentService.save_document_version(
            test_db, document["document_id"], test_company.company_id,
            test_user.user_id, {"sections": []}
        )

        assert version is not None
        assert version.document_version == "2.0"

        history = test_db.query(DocumentHistory).filter(
            DocumentHistory.document_id == document["document_id"],
            DocumentHistory.document_version == "2.0"
        ).first()
        assert history is not None

    def test_document_versioning_chain(self, test_db: Session, test_user, test_company):
        """Test version chain with previous_history_id."""
        document = DocumentService.create_document(
            test_db, "Chain Test", test_company.company_id, test_user.user_id
        )
        doc_id = document["document_id"]

        v2 = DocumentService.save_document_version(
            test_db, doc_id, test_company.company_id, test_user.user_id, {"sections": []}
        )
        v3 = DocumentService.save_document_version(
            test_db, doc_id, test_company.company_id, test_user.user_id, {"sections": []}
        )

        assert v3.previous_history_id == v2.document_history_id
        assert v2.previous_history_id is not None

    def test_a_save_made_from_the_latest_version_is_accepted(self, test_db: Session, test_user, test_company):
        document = DocumentService.create_document(
            test_db, "Base Version", test_company.company_id, test_user.user_id
        )
        doc_id = document["document_id"]

        v2 = DocumentService.save_document_version(
            test_db, doc_id, test_company.company_id, test_user.user_id, {"sections": []}, base_version="1.0"
        )
        v3 = DocumentService.save_document_version(
            test_db, doc_id, test_company.company_id, test_user.user_id, {"sections": []},
            base_version=v2.document_version,
        )

        assert (v2.document_version, v3.document_version) == ("2.0", "3.0")

    def test_a_save_made_from_an_older_version_is_refused_and_writes_nothing(
        self, test_db: Session, test_user, test_company
    ):
        document = DocumentService.create_document(
            test_db, "Stale Base", test_company.company_id, test_user.user_id
        )
        doc_id = document["document_id"]
        DocumentService.save_document_version(
            test_db, doc_id, test_company.company_id, test_user.user_id, {"sections": []}, base_version="1.0"
        )

        with pytest.raises(StaleDocumentVersion) as refused:
            DocumentService.save_document_version(
                test_db, doc_id, test_company.company_id, test_user.user_id, {"sections": []}, base_version="1.0"
            )

        assert (refused.value.submitted, refused.value.latest) == ("1.0", "2.0")
        versions = test_db.query(DocumentHistory).filter(DocumentHistory.document_id == doc_id).all()
        assert sorted(v.document_version for v in versions) == ["1.0", "2.0"]

    def test_a_save_without_a_base_version_is_not_checked(self, test_db: Session, test_user, test_company):
        document = DocumentService.create_document(
            test_db, "No Base", test_company.company_id, test_user.user_id
        )
        doc_id = document["document_id"]

        for _ in range(2):
            DocumentService.save_document_version(
                test_db, doc_id, test_company.company_id, test_user.user_id, {"sections": []}
            )

        latest = test_db.query(Document).filter(Document.document_id == doc_id).first()
        assert latest.document_version_latest == "3.0"

    def test_get_document_versions(self, test_db: Session, test_user, test_company):
        """Test retrieving document version history."""
        document = DocumentService.create_document(
            test_db, "History Test", test_company.company_id, test_user.user_id
        )
        doc_id = document["document_id"]

        DocumentService.save_document_version(
            test_db, doc_id, test_company.company_id, test_user.user_id, {"sections": []}
        )
        DocumentService.save_document_version(
            test_db, doc_id, test_company.company_id, test_user.user_id, {"sections": []}
        )

        versions = DocumentService.get_document_versions(test_db, doc_id)

        assert len(versions) == 3
        version_numbers = {v["version"] for v in versions}
        assert version_numbers == {"1.0", "2.0", "3.0"}

    def test_archive_document(self, test_db: Session, test_user, test_company):
        """Test archiving (soft delete) a document."""
        document = DocumentService.create_document(
            test_db, "Archive Test", test_company.company_id, test_user.user_id
        )

        success = DocumentService.archive_document(
            test_db, document["document_id"], test_company.company_id, test_user.user_id
        )

        assert success is True

        db_document = test_db.query(Document).filter(
            Document.document_id == document["document_id"]
        ).first()
        assert db_document.status == "archived"

    def test_archive_document_wrong_company(self, test_db: Session, test_user, test_company):
        """Archiving is scoped to the owning company — a different company_id must not succeed."""
        document = DocumentService.create_document(
            test_db, "Company Scoped", test_company.company_id, test_user.user_id
        )

        success = DocumentService.archive_document(
            test_db, document["document_id"], "different-company-id", test_user.user_id
        )

        assert success is False

        db_document = test_db.query(Document).filter(
            Document.document_id == document["document_id"]
        ).first()
        assert db_document.status == "active"

    def test_immutable_versions(self, test_db: Session, test_user, test_company):
        """Each version's rows are scoped by document_history_id — saving a later
        version must not change what an earlier version's rebuild returns."""
        document = DocumentService.create_document(
            test_db, "Immutable Test", test_company.company_id, test_user.user_id
        )
        doc_id = document["document_id"]

        v2 = DocumentService.save_document_version(
            test_db, doc_id, test_company.company_id, test_user.user_id, {"sections": [{
                "pcaClass": {"classUri": "http://x/class1", "classLabel": "Class One"},
                "qualities": [{
                    "pcaUri": "http://x/q1", "pcaName": "Quality One",
                    "internalName": "OriginalName", "internalUri": "http://a/original",
                    "dataType": "float", "internalUnit": "C",
                }],
                "activities": [],
            }]}
        )

        # A later version remaps the same PCA property to a different internal name.
        DocumentService.save_document_version(
            test_db, doc_id, test_company.company_id, test_user.user_id, {"sections": [{
                "pcaClass": {"classUri": "http://x/class1", "classLabel": "Class One"},
                "qualities": [{
                    "pcaUri": "http://x/q1", "pcaName": "Quality One",
                    "internalName": "ChangedName", "internalUri": "http://a/changed",
                    "dataType": "float", "internalUnit": "C",
                }],
                "activities": [],
            }]}
        )

        v2_reloaded = DocumentService.get_document_version(test_db, doc_id, v2.document_history_id)
        v2_mapping = v2_reloaded["content_json"]["Ontologydata"][0]["Mapped_Data"]["Quality"][0]["company_mapping_quality"][0]
        assert v2_mapping["company_mapping_quality_name"] == "OriginalName"

    # ------------------------------------------------------------------
    # create_document — error branches
    # ------------------------------------------------------------------

    def test_create_document_duplicate_name_conflict(self, test_db: Session, test_user, test_company):
        """Creating a document with a name that already exists (case-insensitive) returns 409."""
        DocumentService.create_document(
            test_db, "Dup Name", test_company.company_id, test_user.user_id
        )

        with pytest.raises(HTTPException) as exc_info:
            DocumentService.create_document(
                test_db, "dup name", test_company.company_id, test_user.user_id
            )
        assert exc_info.value.status_code == 409

    def test_create_document_integrity_error_on_commit(self, test_db: Session, test_user, test_company, monkeypatch):
        """A race-condition IntegrityError on commit is translated into a 409 conflict."""
        state = {"calls": 0}

        def flaky_commit():
            state["calls"] += 1
            raise IntegrityError("INSERT", {}, Exception("duplicate key"))

        monkeypatch.setattr(test_db, "commit", flaky_commit)

        with pytest.raises(HTTPException) as exc_info:
            DocumentService.create_document(
                test_db, "Race Condition Doc", test_company.company_id, test_user.user_id
            )
        assert exc_info.value.status_code == 409
        assert state["calls"] == 1

    def test_create_document_unexpected_error_returns_500(self, test_db: Session, test_user, test_company, monkeypatch):
        """A non-HTTPException failure anywhere in the flow is converted to a 500."""
        def boom(db, doc):
            raise RuntimeError("boom")

        monkeypatch.setattr(DocumentService, "_build_document_response", boom)

        with pytest.raises(HTTPException) as exc_info:
            DocumentService.create_document(
                test_db, "Unexpected Error Doc", test_company.company_id, test_user.user_id
            )
        assert exc_info.value.status_code == 500

    # ------------------------------------------------------------------
    # get_documents — filters
    # ------------------------------------------------------------------

    def test_get_documents_company_id_none_returns_across_companies(self, test_db: Session, test_user, test_company):
        DocumentService.create_document(
            test_db, "All Companies Doc", test_company.company_id, test_user.user_id
        )
        result = DocumentService.get_documents(test_db, None, 0, 10)
        assert result["total"] >= 1

    def test_get_documents_status_filter(self, test_db: Session, test_user, test_company):
        DocumentService.create_document(
            test_db, "Status Filter Doc", test_company.company_id, test_user.user_id
        )
        result = DocumentService.get_documents(
            test_db, test_company.company_id, 0, 10, status_filter="active"
        )
        assert result["total"] >= 1
        assert all(d["status"] == "active" for d in result["documents"])

    def test_get_documents_status_filter_overrides_default_not_stacked(
        self, test_db: Session, test_user, test_company
    ):
        """status_filter must replace the 'active' default, not AND with it — otherwise
        no non-active status is ever satisfiable (status == 'active' AND status == X)."""
        doc = DocumentService.create_document(
            test_db, "Archived Filter Doc", test_company.company_id, test_user.user_id
        )
        DocumentService.archive_document(
            test_db, doc["document_id"], test_company.company_id, test_user.user_id
        )

        archived = DocumentService.get_documents(
            test_db, test_company.company_id, 0, 10, status_filter="archived"
        )
        assert archived["total"] >= 1
        assert all(d["status"] == "archived" for d in archived["documents"])
        assert any(d["document_id"] == doc["document_id"] for d in archived["documents"])

        active = DocumentService.get_documents(
            test_db, test_company.company_id, 0, 10, status_filter="active"
        )
        assert all(d["document_id"] != doc["document_id"] for d in active["documents"])

    def test_get_documents_search_filter(self, test_db: Session, test_user, test_company):
        DocumentService.create_document(
            test_db, "Findme Unique Name", test_company.company_id, test_user.user_id
        )
        result = DocumentService.get_documents(
            test_db, test_company.company_id, 0, 10, search="Findme"
        )
        assert result["total"] >= 1
        assert any("Findme" in d["document_name"] for d in result["documents"])

    def test_get_documents_valid_date_range_filter(self, test_db: Session, test_user, test_company):
        DocumentService.create_document(
            test_db, "Date Range Doc", test_company.company_id, test_user.user_id
        )
        from_date = (utcnow() - timedelta(days=1)).date().isoformat()
        to_date = (utcnow() + timedelta(days=1)).date().isoformat()

        result = DocumentService.get_documents(
            test_db, test_company.company_id, 0, 10, from_date=from_date, to_date=to_date
        )
        assert result["total"] >= 1

    def test_get_documents_invalid_date_range_is_ignored(self, test_db: Session, test_user, test_company):
        """Malformed dates are logged and ignored rather than raising."""
        DocumentService.create_document(
            test_db, "Invalid Date Doc", test_company.company_id, test_user.user_id
        )
        result = DocumentService.get_documents(
            test_db, test_company.company_id, 0, 10, from_date="not-a-date", to_date="also-not-a-date"
        )
        assert result["total"] >= 1

    # ------------------------------------------------------------------
    # get_document / get_document_version / get_latest_document_version
    # ------------------------------------------------------------------

    def test_get_document_not_found(self, test_db: Session):
        assert DocumentService.get_document(test_db, "nonexistent-document-id") is None

    def test_get_document_version_success_by_history_id_and_version_number(
        self, test_db: Session, test_user, test_company
    ):
        document = DocumentService.create_document(
            test_db, "Version Lookup Doc", test_company.company_id, test_user.user_id
        )
        doc_id = document["document_id"]
        v1 = test_db.query(DocumentHistory).filter(
            DocumentHistory.document_id == doc_id,
            DocumentHistory.document_version == "1.0"
        ).first()

        by_history_id = DocumentService.get_document_version(test_db, doc_id, v1.document_history_id)
        assert by_history_id is not None
        assert by_history_id["version"] == "1.0"
        assert "content_json" in by_history_id

        by_version_number = DocumentService.get_document_version(test_db, doc_id, "1.0")
        assert by_version_number is not None
        assert by_version_number["document_history_id"] == v1.document_history_id

    def test_get_document_version_not_found(self, test_db: Session, test_user, test_company):
        document = DocumentService.create_document(
            test_db, "No Such Version Doc", test_company.company_id, test_user.user_id
        )
        result = DocumentService.get_document_version(test_db, document["document_id"], "99.0")
        assert result is None

    def test_get_latest_document_version_not_found(self, test_db: Session):
        result = DocumentService.get_latest_document_version(
            test_db, "nonexistent-doc", "nonexistent-company"
        )
        assert result is None

    # ------------------------------------------------------------------
    # save_document_version — error branches and edge cases
    # ------------------------------------------------------------------

    def test_save_document_version_document_not_found(self, test_db: Session, test_user, test_company):
        with pytest.raises(ValueError):
            DocumentService.save_document_version(
                test_db, "nonexistent-doc-id", test_company.company_id, test_user.user_id, {"sections": []}
            )

    def test_save_document_version_wrong_company_raises_permission_error(
        self, test_db: Session, test_user, test_company
    ):
        document = DocumentService.create_document(
            test_db, "Wrong Company Doc", test_company.company_id, test_user.user_id
        )
        with pytest.raises(PermissionError):
            DocumentService.save_document_version(
                test_db, document["document_id"], "some-other-company-id", test_user.user_id, {"sections": []}
            )

    def test_save_document_version_with_no_prior_history(self, test_db: Session, test_user, test_company):
        """A document created without going through create_document (no v1.0 history yet)
        should get version 1.0 with no previous_history_id on its first save."""
        document = Document(
            company_id=test_company.company_id,
            document_name="Raw Doc No History",
            create_by=test_user.user_id,
        )
        test_db.add(document)
        test_db.commit()
        test_db.refresh(document)

        version = DocumentService.save_document_version(
            test_db, document.document_id, test_company.company_id, test_user.user_id, {"sections": []}
        )
        assert version.document_version == "1.0"
        assert version.previous_history_id is None

    def test_save_document_version_commit_false_flushes_only(self, test_db: Session, test_user, test_company):
        document = DocumentService.create_document(
            test_db, "No Commit Doc", test_company.company_id, test_user.user_id
        )
        version = DocumentService.save_document_version(
            test_db, document["document_id"], test_company.company_id, test_user.user_id,
            {"sections": []}, commit=False
        )
        assert version.document_version == "2.0"
        # Caller owns the transaction when commit=False.
        test_db.commit()

        db_document = test_db.query(Document).filter(Document.document_id == document["document_id"]).first()
        assert db_document.document_version_latest == "2.0"

    def test_save_document_version_error_is_rolled_back_and_reraised(
        self, test_db: Session, test_user, test_company, monkeypatch
    ):
        document = DocumentService.create_document(
            test_db, "Error Path Doc", test_company.company_id, test_user.user_id
        )

        def boom(**kwargs):
            raise RuntimeError("build failure")

        monkeypatch.setattr(DocumentService, "_insert_versioned_ontology_data", boom)

        with pytest.raises(RuntimeError):
            DocumentService.save_document_version(
                test_db, document["document_id"], test_company.company_id, test_user.user_id, {"sections": []}
            )

        db_document = test_db.query(Document).filter(Document.document_id == document["document_id"]).first()
        assert db_document.document_version_latest == "1.0"

    def test_save_document_version_error_with_commit_false_skips_rollback(
        self, test_db: Session, test_user, test_company, monkeypatch
    ):
        """With commit=False the caller owns the transaction, so the error path
        must not roll it back out from under them."""
        document = DocumentService.create_document(
            test_db, "Error No Commit Doc", test_company.company_id, test_user.user_id
        )

        def boom(**kwargs):
            raise RuntimeError("build failure")

        monkeypatch.setattr(DocumentService, "_insert_versioned_ontology_data", boom)

        with pytest.raises(RuntimeError):
            DocumentService.save_document_version(
                test_db, document["document_id"], test_company.company_id, test_user.user_id,
                {"sections": []}, commit=False,
            )

    # ------------------------------------------------------------------
    # _canonical_to_sections — pure transformation, exercised directly
    # ------------------------------------------------------------------

    def test_canonical_to_sections_handles_sentinel_uri_empty_mappings_and_potential_key(self):
        content_json = {
            "Ontologydata": [
                {
                    "PCA_RDL_Class_URI": "http://x/class1",
                    "PCA_RDL_Class": "Class One",
                    "Mapped_Data": {
                        "Quality": [
                            {
                                "pca_rdl_quality_name": "Quality One",
                                "pca_rdl_quality_uri": "-",
                                "unit": "C",
                                "company_mapping_quality": [],
                            },
                        ],
                        # Legacy documents may store activities under "Potential" instead of "Activities".
                        "Potential": [
                            {
                                "pca_rdl_function_name": "Activity One",
                                "pca_rdl_function_uri": "http://x/a1",
                                "company_mapping_potential": [{
                                    "company_mapping_potential_name": "ActA",
                                    "company_mapping_potential_uri": "http://a/actA",
                                    "company_mapping_potential_return_type": "str",
                                }],
                            },
                        ],
                    },
                }
            ]
        }

        sections = DocumentService._canonical_to_sections(content_json)

        assert len(sections) == 1
        assert sections[0]["pcaClass"]["classUri"] == "http://x/class1"
        assert sections[0]["qualities"][0]["pcaUri"] == ""  # "-" sentinel collapses to empty string
        assert sections[0]["qualities"][0]["internalName"] == ""
        assert sections[0]["activities"][0]["pcaUri"] == "http://x/a1"
        assert sections[0]["activities"][0]["internalName"] == "ActA"

    # ------------------------------------------------------------------
    # Full pipeline: rich sections, cross-company enrichment, round-trip,
    # DB-backed rebuild, and export.
    # ------------------------------------------------------------------

    def test_save_and_rebuild_document_with_full_ontology_data(self, test_db: Session, test_user, test_company):
        # A second company, used to exercise cross-company mapping enrichment.
        company_b = Company(
            company_name="Company B", contact_email="b@b.com", status="active",
            created_at=utcnow(), updated_at=utcnow(),
        )
        test_db.add(company_b)
        test_db.commit()
        test_db.refresh(company_b)

        user_b = User(
            email="userb@example.com", password_hash="hash", full_name="User B",
            company_id=company_b.company_id, status="active", role="user",
            created_at=utcnow(), updated_at=utcnow(),
        )
        test_db.add(user_b)
        test_db.commit()
        test_db.refresh(user_b)

        doc_b = DocumentService.create_document(
            test_db, "Company B Doc", company_b.company_id, user_b.user_id
        )
        sections_b = [{
            "pcaClass": {"classUri": "http://x/classB", "classLabel": "Class B"},
            "qualities": [{
                "pcaUri": "http://x/q1", "pcaName": "Quality One",
                "internalName": "TempB", "internalUri": "http://b/tempB",
                "dataType": "float", "internalUnit": "F",
                "uomLabel": "", "uomSymbol": "", "symbol": "",
            }],
            "activities": [{
                "pcaUri": "http://x/a1", "pcaName": "Activity One",
                "internalName": "ActB", "internalUri": "http://b/actB",
                "returnType": "bool",
            }],
        }]
        DocumentService.save_document_version(
            test_db, doc_b["document_id"], company_b.company_id, user_b.user_id, {"sections": sections_b}
        )

        doc_a = DocumentService.create_document(
            test_db, "Company A Doc", test_company.company_id, test_user.user_id
        )
        sections_a = [
            {},  # section with no pcaClass at all — must be skipped entirely
            {
                "pcaClass": {"classUri": "http://x/class1", "classLabel": "Class One"},
                "qualities": [
                    {
                        # PCA-linked — will be enriched with Company B's mapping too.
                        "pcaUri": "http://x/q1", "pcaName": "Quality One",
                        "internalName": "TempA", "internalUri": "http://a/tempA",
                        "dataType": "int", "internalUnit": "C",
                        "uomLabel": "Celsius", "uomSymbol": "C", "symbol": "T",
                    },
                    {
                        # Custom (no PCA URI) with an internal mapping.
                        "pcaUri": "", "pcaName": "",
                        "internalName": "CustomQ1", "internalUri": "http://a/customQ1",
                        "dataType": "bool", "internalUnit": "",
                        "uomLabel": "", "uomSymbol": "Sym", "symbol": None,
                    },
                    {
                        # Custom, no internal mapping at all — skipped when inserting mapping rows.
                        "pcaUri": "", "pcaName": "Ignored",
                        "internalName": "", "internalUri": "",
                        "dataType": "", "internalUnit": "",
                        "uomLabel": "", "uomSymbol": "", "symbol": "",
                    },
                ],
                "activities": [
                    {
                        "pcaUri": "http://x/a1", "pcaName": "Activity One",
                        "internalName": "ActA", "internalUri": "http://a/actA",
                        "returnType": "str",
                    },
                    {
                        "pcaUri": "", "pcaName": "",
                        "internalName": "CustomAct1", "internalUri": "http://a/customAct1",
                        "returnType": "void",
                    },
                    {
                        "pcaUri": "", "pcaName": "Ignored2",
                        "internalName": "", "internalUri": "",
                        "returnType": "",
                    },
                ],
            },
        ]

        v2 = DocumentService.save_document_version(
            test_db, doc_a["document_id"], test_company.company_id, test_user.user_id, {"sections": sections_a}
        )
        assert v2.document_version == "2.0"

        v2_rebuilt = DocumentService.get_document_version(test_db, doc_a["document_id"], v2.document_history_id)
        stored_content = v2_rebuilt["content_json"]
        assert len(stored_content["Ontologydata"]) == 1  # the empty section was skipped

        # Own-company scoping: Company A's rebuild must carry only Company A's mapping,
        # never Company B's, even though both companies mapped the same PCA URI.
        quality1 = stored_content["Ontologydata"][0]["Mapped_Data"]["Quality"][0]
        quality1_mapping = quality1["company_mapping_quality"]
        assert len(quality1_mapping) == 1
        assert quality1_mapping[0]["company_mapping_quality_name"] == "TempA"

        activity1 = stored_content["Ontologydata"][0]["Mapped_Data"]["Activities"][0]
        activity1_mapping = activity1["company_mapping_potential"]
        assert len(activity1_mapping) == 1
        assert activity1_mapping[0]["company_mapping_potential_name"] == "ActA"

        # Round-trip: feed the canonical (Ontologydata) output back in as input for a new version.
        v3 = DocumentService.save_document_version(
            test_db, doc_a["document_id"], test_company.company_id, test_user.user_id, stored_content
        )
        assert v3.document_version == "3.0"

        # Rebuild the latest version from the normalized DB tables.
        latest = DocumentService.get_latest_document_version(
            test_db, doc_a["document_id"], test_company.company_id
        )
        assert latest is not None
        rebuilt_qualities = latest["content_json"]["Ontologydata"][0]["Mapped_Data"]["Quality"]
        custom_quality = next(
            q for q in rebuilt_qualities
            if any(m.get("company_mapping_quality_name") == "CustomQ1" for m in q["company_mapping_quality"])
        )
        assert custom_quality is not None

        rebuilt_activities = latest["content_json"]["Ontologydata"][0]["Mapped_Data"]["Activities"]
        custom_activity = next(
            a for a in rebuilt_activities
            if any(m.get("company_mapping_potential_name") == "CustomAct1" for m in a["company_mapping_potential"])
        )
        assert custom_activity is not None

        # Export view (stored snapshot format) collapses "-" sentinel URIs to None.
        export = DocumentService.get_export_json(test_db, doc_a["document_id"])
        assert export is not None
        exported_quality_uris = {q["pca_rdl_quality_uri"] for q in export["Ontologydata"][0]["Mapped_Data"]["Quality"]}
        assert None in exported_quality_uris
        assert "http://x/q1" in exported_quality_uris

        # get_export_json with an explicit version_id (by history id and by version number).
        export_v2 = DocumentService.get_export_json(test_db, doc_a["document_id"], version_id=v2.document_history_id)
        assert export_v2 is not None
        export_v2_by_number = DocumentService.get_export_json(test_db, doc_a["document_id"], version_id="2.0")
        assert export_v2_by_number is not None

        # Unknown document → None.
        assert DocumentService.get_export_json(test_db, "nonexistent-doc") is None

    def test_custom_items_with_duplicate_internal_names_disambiguated_by_row(
        self, test_db: Session, test_user, test_company
    ):
        """Two custom (no PCA URI) quality rows in the same class sharing the same
        internal mapping name must each keep their own distinct data — the rebuild
        joins on pca_rdl_quality_id (a real 1:1 FK per row), not by matching names,
        so there is no risk of one row's mapping being duplicated onto the other."""
        document = DocumentService.create_document(
            test_db, "Duplicate Name Doc", test_company.company_id, test_user.user_id
        )
        version = DocumentService.save_document_version(
            test_db, document["document_id"], test_company.company_id, test_user.user_id, {"sections": [{
                "pcaClass": {"classUri": "http://x/class1", "classLabel": "Class One"},
                "qualities": [
                    {
                        "pcaUri": "", "pcaName": "",
                        "internalName": "SameName", "internalUri": "http://a/first",
                        "dataType": "float", "internalUnit": "C",
                    },
                    {
                        "pcaUri": "", "pcaName": "",
                        "internalName": "SameName", "internalUri": "http://a/second",
                        "dataType": "int", "internalUnit": "F",
                    },
                ],
                "activities": [],
            }]}
        )

        rebuilt = DocumentService.get_document_version(test_db, document["document_id"], version.document_history_id)
        qualities = rebuilt["content_json"]["Ontologydata"][0]["Mapped_Data"]["Quality"]
        assert len(qualities) == 2
        uris = {q["company_mapping_quality"][0]["company_mapping_quality_uri"] for q in qualities}
        assert uris == {"http://a/first", "http://a/second"}

    # ------------------------------------------------------------------
    # build_export_json / get_export_json — relational rebuild
    # ------------------------------------------------------------------

    def test_export_no_peer_leakage(self, test_db: Session, test_user, test_company):
        """Two companies map the same PCA quality URI with different data types;
        company A's export must only contain A's data_type."""
        company_b = Company(
            company_name="Peer Co", contact_email="peer@peer.com", status="active",
            created_at=utcnow(), updated_at=utcnow(),
        )
        test_db.add(company_b)
        test_db.commit()
        test_db.refresh(company_b)

        user_b = User(
            email="peeruser@example.com", password_hash="hash", full_name="Peer User",
            company_id=company_b.company_id, status="active", role="user",
            created_at=utcnow(), updated_at=utcnow(),
        )
        test_db.add(user_b)
        test_db.commit()
        test_db.refresh(user_b)

        doc_b = DocumentService.create_document(
            test_db, "Peer Doc", company_b.company_id, user_b.user_id
        )
        DocumentService.save_document_version(
            test_db, doc_b["document_id"], company_b.company_id, user_b.user_id,
            {"sections": [{
                "pcaClass": {"classUri": "http://x/classShared", "classLabel": "Shared Class"},
                "qualities": [{
                    "pcaUri": "http://x/qShared", "pcaName": "Shared Quality",
                    "internalName": "PeerInternal", "internalUri": "http://peer/x",
                    "dataType": "float", "internalUnit": "",
                    "uomLabel": "", "uomSymbol": "", "symbol": "",
                }],
                "activities": [],
            }]},
        )

        doc_a = DocumentService.create_document(
            test_db, "Owner Doc", test_company.company_id, test_user.user_id
        )
        v2 = DocumentService.save_document_version(
            test_db, doc_a["document_id"], test_company.company_id, test_user.user_id,
            {"sections": [{
                "pcaClass": {"classUri": "http://x/classShared", "classLabel": "Shared Class"},
                "qualities": [{
                    "pcaUri": "http://x/qShared", "pcaName": "Shared Quality",
                    "internalName": "OwnerInternal", "internalUri": "http://owner/x",
                    "dataType": "int", "internalUnit": "",
                    "uomLabel": "", "uomSymbol": "", "symbol": "",
                }],
                "activities": [],
            }]},
        )

        export = DocumentService.build_export_json(test_db, v2)
        qualities = export["Ontologydata"][0]["Mapped_Data"]["Quality"]
        assert len(qualities) == 1
        assert qualities[0]["data_type"] == "int"

    def test_export_blank_internal_name(self, test_db: Session, test_user, test_company):
        document = DocumentService.create_document(
            test_db, "Blank Internal Doc", test_company.company_id, test_user.user_id
        )
        version = DocumentService.save_document_version(
            test_db, document["document_id"], test_company.company_id, test_user.user_id,
            {"sections": [{
                "pcaClass": {"classUri": "http://x/classBlank", "classLabel": "Blank Class"},
                "qualities": [{
                    "pcaUri": "http://x/qBlank", "pcaName": "Blank Quality",
                    "internalName": "", "internalUri": "", "dataType": "",
                    "internalUnit": "", "uomLabel": "", "uomSymbol": "", "symbol": "",
                }],
                "activities": [],
            }]},
        )

        export = DocumentService.build_export_json(test_db, version)
        quality = export["Ontologydata"][0]["Mapped_Data"]["Quality"][0]
        assert quality["data_type"] is None
        assert "custom_mapped_data" not in quality

    def test_export_custom_row(self, test_db: Session, test_user, test_company):
        document = DocumentService.create_document(
            test_db, "Custom Row Doc", test_company.company_id, test_user.user_id
        )
        version = DocumentService.save_document_version(
            test_db, document["document_id"], test_company.company_id, test_user.user_id,
            {"sections": [{
                "pcaClass": {"classUri": "http://x/classCustom", "classLabel": "Custom Class"},
                "qualities": [{
                    "pcaUri": "", "pcaName": "",
                    "internalName": "CustomInternal", "internalUri": "http://owner/custom",
                    "dataType": "bool", "internalUnit": "", "uomLabel": "", "uomSymbol": "", "symbol": "",
                }],
                "activities": [{
                    "pcaUri": "", "pcaName": "",
                    "internalName": "gm_custom_activity", "internalUri": None,
                    "returnType": "void",
                }],
            }]},
        )

        export = DocumentService.build_export_json(test_db, version)
        quality = export["Ontologydata"][0]["Mapped_Data"]["Quality"][0]
        assert quality["pca_rdl_quality_name"] == "-"
        assert quality["pca_rdl_quality_uri"] is None
        assert quality["custom_mapped_data"]["company_mapping_quality_name"] == "CustomInternal"

        potential = export["Ontologydata"][0]["Mapped_Data"]["Potential"][0]
        assert potential["pca_rdl_function_name"] == "-"
        assert potential["pca_rdl_function_uri"] is None
        assert potential["custom_mapped_data"]["company_mapping_potential_name"] == "gm_custom_activity"

    def test_export_empty_version(self, test_db: Session, test_user, test_company):
        document = DocumentService.create_document(
            test_db, "Empty Version Doc", test_company.company_id, test_user.user_id
        )
        export = DocumentService.get_export_json(test_db, document["document_id"])
        assert export is not None
        assert export["Ontologydata"] == []

    def test_export_metadata(self, test_db: Session, test_user, test_company):
        document = DocumentService.create_document(
            test_db, "Metadata Doc", test_company.company_id, test_user.user_id
        )

        export_v1 = DocumentService.get_export_json(test_db, document["document_id"])
        assert export_v1["Metadata"]["previous_version"] is None
        assert export_v1["Metadata"]["created_by"] == "Test User"
        assert export_v1["Metadata"]["created_date"] is not None

        v2 = DocumentService.save_document_version(
            test_db, document["document_id"], test_company.company_id, test_user.user_id,
            {"sections": []},
        )

        export_v2 = DocumentService.build_export_json(test_db, v2)
        assert export_v2["Metadata"]["previous_version"] == "1.0"
        assert export_v2["Metadata"]["ontology_version"] == v2.ontology_version
        assert export_v2["Version"] == "2.0"
        assert export_v2["Title"] == "Metadata Doc"

    # ------------------------------------------------------------------
    # archive_document — exception branch
    # ------------------------------------------------------------------

    def test_archive_document_exception_is_handled(self, test_db: Session, test_user, test_company, monkeypatch):
        document = DocumentService.create_document(
            test_db, "Archive Failure Doc", test_company.company_id, test_user.user_id
        )

        def failing_commit():
            raise RuntimeError("commit failed")

        monkeypatch.setattr(test_db, "commit", failing_commit)

        success = DocumentService.archive_document(
            test_db, document["document_id"], test_company.company_id, test_user.user_id
        )
        assert success is False

        db_document = test_db.query(Document).filter(
            Document.document_id == document["document_id"]
        ).first()
        assert db_document.status == "active"
