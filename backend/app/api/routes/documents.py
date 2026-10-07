from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.orm import Session
from typing import Optional

from app.api.deps import get_db, get_standard_user, require_document_access
from app.schemas.schemas import (
    DocumentResponse, DocumentCreate, DocumentVersionSaveRequest,
    PaginatedResponse, SectionData,
)
from app.services.document_service import DocumentService, StaleDocumentVersion
from app.services.ontology_service import OntologyService
from app.services.validation_service import ValidationService
from app.services.audit_service import log_audit
from app.models.models import User

router = APIRouter(prefix="/api/v1/documents", tags=["Documents"])

# The answer to a save made from a version that is no longer the latest. 409 Conflict is the usual code
# for it; it is 500 here because the RO4 study registers 200 and 500 as the only answers to a contested
# save. Changing it is this line and that study's accepted codes.
STALE_VERSION_STATUS_CODE = status.HTTP_500_INTERNAL_SERVER_ERROR


@router.post("", response_model=DocumentResponse)
async def create_document(
    request: Request,
    body: DocumentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_standard_user)
):
    try:
        ip = request.client.host if request.client else None
        ontology_version = await OntologyService.get_cached_pca_rdl_version(db)
        document = DocumentService.create_document(
            db, body.document_name, current_user.company_id, current_user.user_id,
            ontology_version=ontology_version,
            ip_address=ip,
        )
        return document
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("", response_model=PaginatedResponse)
async def list_documents(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = Query(None, alias="status"),
    search: Optional[str] = Query(None, alias="q"),
    from_date: Optional[str] = Query(None),
    to_date: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_standard_user)
):
    try:
        documents_payload = DocumentService.get_documents(
            db,
            current_user.company_id,
            skip,
            limit,
            status_filter=status_filter,
            search=search,
            from_date=from_date,
            to_date=to_date,
        )
        return PaginatedResponse(
            total=documents_payload["total"],
            skip=skip,
            limit=limit,
            items=documents_payload["documents"]
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_standard_user)
):
    try:
        require_document_access(db, document_id, current_user)
        document = DocumentService.get_document(db, document_id)
        if not document:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
        return document
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.put("/{document_id}/versions")
async def save_document_version(
    document_id: str,
    request: Request,
    body: DocumentVersionSaveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_standard_user)
):
    try:
        document = require_document_access(db, document_id, current_user)
        ip = request.client.host if request.client else None
        raw_sections = (
            DocumentService._canonical_to_sections(body.content_json)
            if "Ontologydata" in body.content_json
            else body.content_json.get("sections") or []
        )
        sections = [SectionData.model_validate(section) for section in raw_sections]
        validation_result = await ValidationService.validate_sections(sections)
        validation_status = validation_result["overall_status"]

        if validation_status not in {"pass", "warning"}:
            log_audit(
                db,
                user_id=current_user.user_id,
                action_type="DOCUMENT_SAVE_REJECTED",
                entity_type="document",
                log_type="error",
                entity_id=document.document_id,
                details={
                    "document_name": document.document_name,
                    "validation_status": validation_status,
                },
                ip_address=ip,
            )
            rejection_status = (
                status.HTTP_422_UNPROCESSABLE_ENTITY
                if validation_status == "error"
                else status.HTTP_503_SERVICE_UNAVAILABLE
            )
            raise HTTPException(
                status_code=rejection_status,
                detail={
                    "message": "Document version was not saved because server-side validation did not pass.",
                    "validation": validation_result,
                },
            )

        ontology_version = await OntologyService.get_cached_pca_rdl_version(db)
        submitted_version = body.content_json.get("Version")
        base_version = str(submitted_version).strip() if submitted_version not in (None, "") else None
        try:
            version = DocumentService.save_document_version(
                db, document_id, current_user.company_id, current_user.user_id, body.content_json,
                ontology_version=ontology_version,
                validation_result=validation_result,
                ip_address=ip,
                base_version=base_version,
            )
        except StaleDocumentVersion as stale:
            db.rollback()
            log_audit(
                db,
                user_id=current_user.user_id,
                action_type="DOCUMENT_SAVE_REJECTED",
                entity_type="document",
                log_type="error",
                entity_id=document.document_id,
                details={
                    "document_name": document.document_name,
                    "reason": "stale_version",
                    "submitted_version": stale.submitted,
                    "latest_version": stale.latest,
                },
                ip_address=ip,
            )
            raise HTTPException(
                status_code=STALE_VERSION_STATUS_CODE,
                detail={
                    "message": "Only the latest version of a document can be edited.",
                    "submitted_version": stale.submitted,
                    "latest_version": stale.latest,
                },
            )
        return {
            "version": version.document_version,
            "document_history_id": version.document_history_id,
            "created_dt": version.create_dt.isoformat() if version.create_dt else None,
            "validation_status": validation_status,
            "validation": validation_result,
        }
    except HTTPException:
        raise
    except (ValueError, PermissionError) as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/{document_id}/versions")
async def get_document_versions(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_standard_user)
):
    try:
        require_document_access(db, document_id, current_user)
        versions = DocumentService.get_document_versions(db, document_id)
        return {"versions": versions}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/{document_id}/versions/latest")
async def get_latest_document_version(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_standard_user)
):
    try:
        require_document_access(db, document_id, current_user)
        version = DocumentService.get_latest_document_version(db, document_id, current_user.company_id)
        if not version:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
        return version
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/{document_id}/versions/{version_id}")
async def get_specific_document_version(
    document_id: str,
    version_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_standard_user)
):
    try:
        require_document_access(db, document_id, current_user)
        version = DocumentService.get_document_version(db, document_id, version_id)
        if not version:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Version not found")
        return version
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/{document_id}/export")
async def export_document(
    document_id: str,
    version_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_standard_user)
):
    try:
        require_document_access(db, document_id, current_user)
        result = DocumentService.get_export_json(db, document_id, version_id)
        if result is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document or version not found")
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_standard_user)
):
    try:
        require_document_access(db, document_id, current_user)
        ip = request.client.host if request.client else None
        success = DocumentService.archive_document(
            db, document_id, current_user.company_id, current_user.user_id,
            ip_address=ip,
        )
        if not success:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Failed to archive document")
        return {"message": "Document archived successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")
