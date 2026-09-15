from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.api.deps import get_db, get_current_user, require_document_access
from app.schemas.schemas import (
    DocumentResponse, DocumentCreate, DocumentVersionSaveRequest,
    PaginatedResponse
)
from app.services.document_service import DocumentService
from app.services.ontology_service import OntologyService
from app.models.models import User

router = APIRouter(prefix="/api/v1/documents", tags=["Documents"])


@router.post("", response_model=DocumentResponse)
async def create_document(
    request: DocumentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        ontology_version = await OntologyService.get_cached_pca_rdl_version(db)
        document = DocumentService.create_document(
            db, request.document_name, current_user.company_id, current_user.user_id,
            ontology_version=ontology_version,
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
    company_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        effective_company_id = current_user.company_id
        if company_id and current_user.role == "admin":
            effective_company_id = company_id
        documents_payload = DocumentService.get_documents(
            db,
            effective_company_id,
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
    current_user: User = Depends(get_current_user)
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
    request: DocumentVersionSaveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        require_document_access(db, document_id, current_user)
        ontology_version = await OntologyService.get_cached_pca_rdl_version(db)
        version = DocumentService.save_document_version(
            db, document_id, current_user.company_id, current_user.user_id, request.content_json,
            ontology_version=ontology_version,
        )
        return {
            "version": version.document_version,
            "document_history_id": version.document_history_id,
            "created_dt": version.create_dt.isoformat() if version.create_dt else None,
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
    current_user: User = Depends(get_current_user)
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
    current_user: User = Depends(get_current_user)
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
    current_user: User = Depends(get_current_user)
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
    current_user: User = Depends(get_current_user)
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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        require_document_access(db, document_id, current_user)
        success = DocumentService.archive_document(
            db, document_id, current_user.company_id, current_user.user_id
        )
        if not success:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Failed to archive document")
        return {"message": "Document archived successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")
