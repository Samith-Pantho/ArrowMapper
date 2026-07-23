from unittest.mock import patch
from sqlalchemy.orm import Session

from app.services.audit_service import format_audit_message, log_audit
from app.models.models import AuditLog


class TestFormatAuditMessage:
    """audit_service.format_audit_message"""

    def test_format_message_user_login_success(self):
        msg = format_audit_message("USER_LOGIN", {}, user_name="Alice", log_type="success")
        assert msg == "Successfully logged in by Alice"

    def test_format_message_user_login_error(self):
        msg = format_audit_message("USER_LOGIN", {"error": "bad password"}, user_name="Alice", log_type="error")
        assert msg == "Login failed for Alice, reason: bad password"

    def test_format_message_user_login_error_no_reason(self):
        """Regression test: previously an unparenthesized ternary made this collapse to ""
        whenever no "error" key was supplied — the base message must survive regardless."""
        msg = format_audit_message("USER_LOGIN", {}, user_name="Alice", log_type="error")
        assert msg == "Login failed for Alice"

    def test_format_message_user_logout(self):
        msg = format_audit_message("USER_LOGOUT", {}, user_name="Alice", log_type="success")
        assert msg == "Successfully logged out by Alice"

    def test_format_message_user_create(self):
        msg = format_audit_message("USER_CREATE", {"email": "new@example.com"}, log_type="success")
        assert msg == "New user registered: new@example.com"

    def test_format_message_user_create_error_no_email_no_reason(self):
        """Regression test: with no email and no error key, this used to fall through the
        same broken ternary chain and collapse to "" instead of a generic message."""
        msg = format_audit_message("USER_CREATE", {}, log_type="error")
        assert msg == "New user registration failed"

    def test_format_message_user_role_update(self):
        msg = format_audit_message(
            "USER_ROLE_UPDATE", {"target_email": "u@example.com", "new_role": "admin"}, log_type="success"
        )
        assert msg == 'Changed role for u@example.com to "admin"'

    def test_format_message_company_create(self):
        msg = format_audit_message("COMPANY_CREATE", {"company_name": "Acme"}, log_type="success")
        assert msg == "Registered a company named: Acme"

    def test_format_message_company_update(self):
        msg = format_audit_message("COMPANY_UPDATE", {"company_name": "Acme"}, log_type="success")
        assert msg == "Updated company information for: Acme"

    def test_format_message_company_delete(self):
        msg = format_audit_message("COMPANY_DELETE", {"company_name": "Acme"}, log_type="success")
        assert msg == "Deleted company: Acme"

    def test_format_message_document_create(self):
        msg = format_audit_message("DOCUMENT_CREATE", {"document_name": "Doc1"}, log_type="success")
        assert msg == 'Created document "Doc1"'

    def test_format_message_document_update(self):
        msg = format_audit_message(
            "DOCUMENT_UPDATE", {"document_name": "Doc1", "new_version": "2.0"}, log_type="success"
        )
        assert msg == 'Updated document "Doc1" to version 2.0'

    def test_format_message_document_delete(self):
        msg = format_audit_message("DOCUMENT_DELETE", {"document_name": "Doc1"}, log_type="success")
        assert msg == 'Archived document "Doc1"'

    def test_format_message_mapping_save(self):
        msg = format_audit_message("MAPPING_SAVE", {"count": 5, "entity_type": "quality"}, log_type="success")
        assert msg == "Saved 5 quality mapping(s)"

    def test_format_message_mapping_save_no_entity(self):
        msg = format_audit_message("MAPPING_SAVE", {"count": 5}, log_type="success")
        assert msg == "Saved 5 mapping(s)"

    def test_format_message_mapping_save_error_no_reason(self):
        msg = format_audit_message("MAPPING_SAVE", {"count": 5, "entity_type": "quality"}, log_type="error")
        assert msg == "Failed to save 5 quality mappings"

    def test_format_message_ontology_generate(self):
        msg = format_audit_message(
            "ONTOLOGY_GENERATE", {"ontology_name": "MyOnt", "class_count": 3}, log_type="success"
        )
        assert msg == 'Generated ontology "MyOnt" with 3 class(es)'

    def test_format_message_unknown_action(self):
        msg = format_audit_message("NOT_A_REAL_ACTION", {}, log_type="success")
        assert msg == "Unknown action"

    def test_format_message_info_log_type(self):
        """log_type == 'info' short-circuits to the raw 'message' detail, regardless
        of action_type."""
        msg = format_audit_message("USER_LOGIN", {"message": "custom info text"}, log_type="info")
        assert msg == "custom info text"

    def test_format_message_user_logout_error(self):
        msg = format_audit_message("USER_LOGOUT", {}, user_name="Alice", log_type="error")
        assert msg == "Logout failed for Alice"

    def test_format_message_user_role_update_error(self):
        msg = format_audit_message(
            "USER_ROLE_UPDATE", {"target_email": "u@example.com"}, log_type="error"
        )
        assert msg == "Failed to update role for u@example.com"

    def test_format_message_user_role_update_error_no_email(self):
        msg = format_audit_message(
            "USER_ROLE_UPDATE", {"error": "db error"}, log_type="error"
        )
        assert msg == "Failed to update user role, reason: db error"

    def test_format_message_company_create_error(self):
        msg = format_audit_message("COMPANY_CREATE", {"company_name": "Acme"}, log_type="error")
        assert msg == 'Failed to register company "Acme"'

    def test_format_message_company_update_error(self):
        msg = format_audit_message("COMPANY_UPDATE", {"company_name": "Acme"}, log_type="error")
        assert msg == "Failed to update company information for: Acme"

    def test_format_message_company_delete_error(self):
        msg = format_audit_message("COMPANY_DELETE", {"company_name": "Acme"}, log_type="error")
        assert msg == "Failed to delete company: Acme"

    def test_format_message_document_create_error(self):
        msg = format_audit_message("DOCUMENT_CREATE", {"document_name": "Doc1"}, log_type="error")
        assert msg == 'Failed to create document "Doc1"'

    def test_format_message_document_update_error(self):
        msg = format_audit_message(
            "DOCUMENT_UPDATE", {"document_name": "Doc1", "new_version": "2.0"}, log_type="error"
        )
        assert msg == 'Failed to update document "Doc1" to version 2.0'

    def test_format_message_document_delete_error(self):
        msg = format_audit_message("DOCUMENT_DELETE", {"document_name": "Doc1"}, log_type="error")
        assert msg == 'Failed to archive document "Doc1"'

    def test_format_message_mapping_validate_success(self):
        msg = format_audit_message(
            "MAPPING_VALIDATE", {"entity_type": "quality", "validation_status": "valid"}, log_type="success"
        )
        assert msg == "Successfully marked a quality mapping valid"

    def test_format_message_mapping_validate_error(self):
        msg = format_audit_message(
            "MAPPING_VALIDATE", {"entity_type": "quality", "validation_status": "valid", "error": "boom"},
            log_type="error",
        )
        assert msg == "Failed to mark a quality mapping valid, reason: boom"

    def test_format_message_ontology_load_success(self):
        msg = format_audit_message(
            "ONTOLOGY_LOAD", {"file_name": "pump.ttl", "classes": 3}, log_type="success"
        )
        assert msg == 'Loaded ontology "pump.ttl" with (3 class(es))'

    def test_format_message_ontology_load_no_file_name(self):
        msg = format_audit_message("ONTOLOGY_LOAD", {}, log_type="success")
        assert msg == "Loaded ontology"

    def test_format_message_ontology_load_error(self):
        msg = format_audit_message("ONTOLOGY_LOAD", {"file_name": "pump.ttl"}, log_type="error")
        assert msg == 'Failed to load ontology "pump.ttl"'

    def test_format_message_ontology_generate_error(self):
        msg = format_audit_message("ONTOLOGY_GENERATE", {"ontology_name": "MyOnt"}, log_type="error")
        assert msg == 'Failed to generate ontology "MyOnt"'

    def test_format_message_ontology_download_success(self):
        msg = format_audit_message("ONTOLOGY_DOWNLOAD", {"file_name": "pump.ttl"}, log_type="success")
        assert msg == 'Downloaded "pump.ttl"'

    def test_format_message_ontology_download_no_file_name(self):
        msg = format_audit_message("ONTOLOGY_DOWNLOAD", {}, log_type="success")
        assert msg == "Downloaded ontology file"

    def test_format_message_ontology_download_error(self):
        msg = format_audit_message("ONTOLOGY_DOWNLOAD", {"file_name": "pump.ttl"}, log_type="error")
        assert msg == 'Failed to download "pump.ttl"'


class TestLogAudit:
    """audit_service.log_audit"""

    def test_log_audit_creates_entry(self, test_db: Session):
        log_audit(
            test_db, user_id="user-1", action_type="USER_LOGIN",
            entity_type="session", log_type="success",
        )

        entry = test_db.query(AuditLog).filter(AuditLog.action_type == "USER_LOGIN").first()
        assert entry is not None
        assert entry.user_id == "user-1"
        assert entry.entity_type == "session"

    def test_log_audit_captures_ip(self, test_db: Session):
        log_audit(
            test_db, user_id="user-1", action_type="USER_LOGIN",
            entity_type="session", log_type="success", ip_address="1.2.3.4",
        )

        entry = test_db.query(AuditLog).filter(AuditLog.action_type == "USER_LOGIN").first()
        assert entry.ip_address == "1.2.3.4"

    def test_log_audit_invalid_log_type(self, test_db: Session):
        log_audit(
            test_db, user_id="user-1", action_type="USER_LOGIN",
            entity_type="session", log_type="bogus",
        )

        entry = test_db.query(AuditLog).filter(AuditLog.action_type == "USER_LOGIN").first()
        assert entry.log_type == "info"

    def test_log_audit_db_error_rollback(self, test_db: Session):
        with patch.object(test_db, "commit", side_effect=Exception("db error")), \
             patch.object(test_db, "rollback") as mock_rollback:
            log_audit(
                test_db, user_id="user-1", action_type="USER_LOGIN",
                entity_type="session", log_type="success",
            )

        mock_rollback.assert_called_once()
