import uuid

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.models import Company, User, AuditLog, Document, DocumentHistory, OntologyFile


class TestModelCreation:
    """Basic ORM creation / persistence for each model."""

    def test_company_creation(self, test_db: Session):
        company = Company(
            company_name="Acme Corp", contact_email="contact@acme.com",
            contact_phone="555-1234", status="active",
        )
        test_db.add(company)
        test_db.commit()
        test_db.refresh(company)

        assert company.company_id is not None
        assert company.company_name == "Acme Corp"
        assert company.contact_email == "contact@acme.com"
        assert company.contact_phone == "555-1234"
        assert company.status == "active"

    def test_company_uuid_auto_generated(self, test_db: Session):
        company_a = Company(company_name="Company A")
        company_b = Company(company_name="Company B")
        test_db.add_all([company_a, company_b])
        test_db.commit()

        assert uuid.UUID(company_a.company_id)
        assert uuid.UUID(company_b.company_id)
        assert company_a.company_id != company_b.company_id

    def test_user_creation(self, test_db: Session):
        company = Company(company_name="Acme Corp")
        test_db.add(company)
        test_db.commit()

        user = User(
            company_id=company.company_id, email="alice@acme.com", full_name="Alice",
            password_hash="hashed", role="user", status="active",
        )
        test_db.add(user)
        test_db.commit()
        test_db.refresh(user)

        assert user.user_id is not None
        assert user.company_id == company.company_id
        assert user.email == "alice@acme.com"

    def test_user_email_unique_constraint(self, test_db: Session):
        company = Company(company_name="Acme Corp")
        test_db.add(company)
        test_db.commit()

        test_db.add(User(
            company_id=company.company_id, email="dup@acme.com",
            password_hash="hashed", role="user",
        ))
        test_db.commit()

        test_db.add(User(
            company_id=company.company_id, email="dup@acme.com",
            password_hash="hashed", role="user",
        ))
        with pytest.raises(IntegrityError):
            test_db.commit()
        test_db.rollback()

    def test_audit_log_creation(self, test_db: Session):
        log = AuditLog(
            user_id="user-1", action_type="USER_LOGIN", entity_type="session",
            entity_id="entity-1", ip_address="1.2.3.4", details="Logged in",
            log_type="success",
        )
        test_db.add(log)
        test_db.commit()
        test_db.refresh(log)

        assert log.audit_log_id is not None
        assert log.action_type == "USER_LOGIN"
        assert log.ip_address == "1.2.3.4"
        assert log.create_dt is not None

    def test_document_creation(self, test_db: Session):
        company = Company(company_name="Acme Corp")
        test_db.add(company)
        test_db.commit()

        document = Document(
            company_id=company.company_id, document_name="Doc1", create_by="user-1",
        )
        test_db.add(document)
        test_db.commit()
        test_db.refresh(document)

        assert document.document_id is not None
        assert document.company_id == company.company_id
        assert document.document_version_latest == "1.0"
        assert document.status == "active"

    def test_document_history_creation(self, test_db: Session):
        company = Company(company_name="Acme Corp")
        test_db.add(company)
        test_db.commit()
        document = Document(company_id=company.company_id, document_name="Doc1", create_by="user-1")
        test_db.add(document)
        test_db.commit()

        history = DocumentHistory(
            document_id=document.document_id, company_id=company.company_id,
            document_version="1.0", content_json={"Title": "Doc1"}, create_by="user-1",
        )
        test_db.add(history)
        test_db.commit()
        test_db.refresh(history)

        assert history.document_history_id is not None
        assert history.document_id == document.document_id
        assert history.content_json == {"Title": "Doc1"}

    def test_ontology_file_creation(self, test_db: Session):
        record = OntologyFile(
            file_name="pump.ttl", file_path="/storage/pump.ttl",
            created_by="user-1", created_by_name="Alice",
        )
        test_db.add(record)
        test_db.commit()
        test_db.refresh(record)

        assert record.file_id is not None
        assert record.file_name == "pump.ttl"
        assert record.created_by_name == "Alice"


class TestModelRelationships:
    """SQLAlchemy relationship() wiring."""

    def test_company_user_relationship(self, test_db: Session):
        company = Company(company_name="Acme Corp")
        test_db.add(company)
        test_db.commit()

        user_a = User(company_id=company.company_id, email="a@acme.com", password_hash="h", role="user")
        user_b = User(company_id=company.company_id, email="b@acme.com", password_hash="h", role="user")
        test_db.add_all([user_a, user_b])
        test_db.commit()
        test_db.refresh(company)

        assert {u.email for u in company.users} == {"a@acme.com", "b@acme.com"}

    def test_user_audit_log_relationship(self, test_db: Session):
        company = Company(company_name="Acme Corp")
        test_db.add(company)
        test_db.commit()
        user = User(company_id=company.company_id, email="alice@acme.com", password_hash="h", role="user")
        test_db.add(user)
        test_db.commit()

        test_db.add_all([
            AuditLog(user_id=user.user_id, action_type="USER_LOGIN", entity_type="session"),
            AuditLog(user_id=user.user_id, action_type="USER_LOGOUT", entity_type="session"),
        ])
        test_db.commit()
        test_db.refresh(user)

        assert {log.action_type for log in user.audit_logs} == {"USER_LOGIN", "USER_LOGOUT"}
