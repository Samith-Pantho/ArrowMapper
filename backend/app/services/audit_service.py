from sqlalchemy.orm import Session
from app.models.models import AuditLog

AUDIT_ACTIONS = [
    "USER_LOGIN",
    "USER_LOGOUT",
    "USER_CREATE",
    "USER_ROLE_UPDATE",
    "COMPANY_CREATE",
    "COMPANY_UPDATE",
    "COMPANY_DELETE",
    "DOCUMENT_CREATE",
    "DOCUMENT_UPDATE",
    "DOCUMENT_DELETE",
    "MAPPING_SAVE",
    "MAPPING_VALIDATE",
    "ONTOLOGY_LOAD",
    "ONTOLOGY_GENERATE",
    "ONTOLOGY_DOWNLOAD",
    "INFO"
]

AUDIT_LOG_TYPES = ["success", "error", "info"]


def format_audit_message(action_type: str, details: dict, user_name: str = None, log_type: str = "info") -> str:
    d = details or {}
    error = d.get("error", "")

    if log_type == "info":
        return d.get("message", "")
    
    if action_type == "USER_LOGIN":
        if log_type == "error":
            return "Login failed" + (f" for {user_name}" if user_name else "") + ", reason: " + error if error else ""
        return "Successfully logged in" + (f" by {user_name}" if user_name else "")

    elif action_type == "USER_LOGOUT":
        if log_type == "error":
            return "Logout failed" + (f" for {user_name}" if user_name else "") + ", reason: " + error if error else ""
        return "Successfully logged out" + (f" by {user_name}" if user_name else "")

    elif action_type == "USER_CREATE":
        email = d.get("email", "")
        if log_type == "error":
            return f"New user registration failed: {email}" if email else "New user registration failed" + ", reason: " + error if error else ""
        return f"New user registered: {email}" if email else "New user registered"

    elif action_type == "USER_ROLE_UPDATE":
        email = d.get("target_email", "")
        new_role = d.get("new_role", "")
        if log_type == "error":
            return f'Failed to update role for {email}' if email else "Failed to update user role" + ", reason: " + error if error else ""
        return f'Changed role for {email} to "{new_role}"' if email else f'Changed a user\'s role to "{new_role}"'

    elif action_type == "COMPANY_CREATE":
        name = d.get("company_name", "")
        if log_type == "error":
            return f'Failed to register company "{name}"' if name else "Failed to register company" + ", reason: " + error if error else ""
        return f'Registered a company named: {name}' if name else "Created a new company"

    elif action_type == "COMPANY_UPDATE":
        name = d.get("company_name", "")
        if log_type == "error":
            return f'Failed to update company information for: {name}' if name else "Failed to update company" + ", reason: " + error if error else ""
        return f'Updated company information for: {name}' if name else "Updated a company's information"


    elif action_type == "COMPANY_DELETE":
        name = d.get("company_name", "")
        if log_type == "error":
            return f'Failed to delete company: {name}' if name else "Failed to delete company" + ", reason: " + error if error else ""
        return f'Deleted company: {name}' if name else "Deleted a company"

    elif action_type == "DOCUMENT_CREATE":
        name = d.get("document_name", "")
        if log_type == "error":
            return f'Failed to create document "{name}"' if name else "Failed to create document" + ", reason: " + error if error else ""
        return f'Created document "{name}"' if name else "Created a new document"

    elif action_type == "DOCUMENT_UPDATE":
        name = d.get("document_name", "")
        version = d.get("new_version", "")
        if log_type == "error":
            return f'Failed to update document "{name}" to version {version}' if name else "Failed to update document" + ", reason: " + error if error else ""
        return f'Updated document "{name}" to version {version}' if name else "Updated a document"

    elif action_type == "DOCUMENT_DELETE":
        name = d.get("document_name", "")
        if log_type == "error":
            return f'Failed to archive document "{name}"' if name else "Failed to archive document" + ", reason: " + error if error else ""
        return f'Archived document "{name}"' if name else "Archived a document"

    elif action_type == "MAPPING_SAVE":
        count = d.get("count", 0)
        entity = d.get("entity_type", "")
        label = f"{entity} " if entity else ""
        if log_type == "error":
            return f"Failed to save {count} {label} mappings" + ", reason: " + error if error else ""
        return f"Saved {count} {label} mapping(s)"

    elif action_type == "MAPPING_VALIDATE":
        entity = d.get("entity_type", "")
        validation_status = d.get("validation_status", "")
        if log_type == "error":
            return f"Failed to mark a {entity} mapping {validation_status}, reason: " + error if error else ""
        return f"Successfully marked a {entity} mapping {validation_status}"

    elif action_type == "ONTOLOGY_LOAD":
        file_name = d.get("file_name", "")
        if log_type == "error":
            return f'Failed to load ontology "{file_name}"' if file_name else "Failed to load ontology" + ", reason: " + error if error else ""
        classes = d.get("classes", 0)
        return f'Loaded ontology "{file_name}" with ({classes} class(es))' if file_name else "Loaded ontology"

    elif action_type == "ONTOLOGY_GENERATE":
        ont_name = d.get("ontology_name", "")
        if log_type == "error":
            return f'Failed to generate ontology "{ont_name}"' if ont_name else "Failed to generate ontology" + ", reason: " + error if error else ""
        class_count = d.get("class_count", 0)
        return f'Generated ontology "{ont_name}" with {class_count} class(es)' if ont_name else "Generated ontology"

    elif action_type == "ONTOLOGY_DOWNLOAD":
        file_name = d.get("file_name", "")
        if log_type == "error":
            return f'Failed to download "{file_name}"' if file_name else "Download failed" + ", reason: " + error if error else ""
        return f'Downloaded "{file_name}"' if file_name else "Downloaded ontology file"

    return "Unknown action"


def log_audit(
    db: Session,
    user_id: str,
    action_type: str,
    entity_type: str,
    log_type: str = "info",
    entity_id: str = None,
    details: dict = None,
    ip_address: str = None,
):
    try:
        detail_message = format_audit_message(action_type, details, log_type=log_type)
        
        log = AuditLog(
            user_id=user_id,
            action_type=action_type,
            entity_type=entity_type,
            entity_id=entity_id,
            details=detail_message,
            log_type=log_type if log_type in AUDIT_LOG_TYPES else "info",
            ip_address=ip_address,
        )
        db.add(log)
        db.commit()
    except Exception:
        db.rollback()
