from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import desc
from sqlalchemy.orm import Session
from typing import List
import io

from app.api.deps import get_db, get_current_user
from app.models.models import (
    User, Document, DocumentHistory,
    PCArdlOntology, PCArdlQuality, PCArdlPotential,
    CompanyMappingQuality, CompanyMappingPotential,
)
from app.services.comparison_service import ComparisonService

router = APIRouter(prefix="/api/v1/comparison", tags=["Comparison"])


@router.get("/")
async def compare_companies(
    company_ids: List[str] = Query([]),
    mapping_type: str = Query("quality", enum=["quality", "potential"]),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Compare ontology mappings across multiple companies."""
    if not company_ids:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="At least one company_id is required")
    try:
        return ComparisonService.compare_companies(db, company_ids, mapping_type)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


# ── New endpoints for standalone comparison page ──────────────────────────────

@router.get("/my-classes")
async def get_my_classes(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns all PCA RDL classes mapped by the current user's company,
    each with the list of document versions that include the class.
    Versions are ordered newest first.
    """
    rows = (
        db.query(
            PCArdlOntology.pca_rdl_class_uri,
            PCArdlOntology.pca_rdl_class,
            DocumentHistory.document_history_id,
            DocumentHistory.document_version,
            DocumentHistory.create_dt,
            Document.document_id,
            Document.document_name,
        )
        .join(DocumentHistory, PCArdlOntology.document_history_id == DocumentHistory.document_history_id)
        .join(Document, DocumentHistory.document_id == Document.document_id)
        .filter(
            Document.company_id == current_user.company_id,
            Document.status != "deleted",
        )
        .order_by(desc(DocumentHistory.create_dt))
        .all()
    )

    class_map: dict = {}
    for class_uri, class_label, ver_id, version, create_dt, doc_id, doc_name in rows:
        if class_uri not in class_map:
            class_map[class_uri] = {
                "class_uri": class_uri,
                "class_label": class_label or class_uri,
                "versions": [],
            }
        class_map[class_uri]["versions"].append({
            "doc_id": doc_id,
            "doc_name": doc_name,
            "version_id": ver_id,
            "version": version,
            "create_dt": create_dt.isoformat() if create_dt else None,
        })

    return sorted(class_map.values(), key=lambda c: c["class_label"])


@router.get("/class-versions")
async def get_class_versions(
    class_uri: str = Query(...),
    company_id: str = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns document versions from a specific company that include a given
    PCA RDL class. Used to populate the comparison-side version dropdown.
    """
    rows = (
        db.query(
            DocumentHistory.document_history_id,
            DocumentHistory.document_version,
            DocumentHistory.create_dt,
            Document.document_id,
            Document.document_name,
        )
        .join(PCArdlOntology, PCArdlOntology.document_history_id == DocumentHistory.document_history_id)
        .join(Document, DocumentHistory.document_id == Document.document_id)
        .filter(
            Document.company_id == company_id,
            Document.status != "deleted",
            PCArdlOntology.pca_rdl_class_uri == class_uri,
        )
        .order_by(desc(DocumentHistory.create_dt))
        .all()
    )

    return [
        {
            "doc_id": doc_id,
            "doc_name": doc_name,
            "version_id": ver_id,
            "version": version,
            "create_dt": create_dt.isoformat() if create_dt else None,
        }
        for ver_id, version, create_dt, doc_id, doc_name in rows
    ]


@router.get("/version-class-data")
async def get_version_class_data(
    version_id: str = Query(...),
    class_uri: str = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns quality and activity mapping data for a specific PCA RDL class
    from a specific document version, using the normalized tables.
    The company is inferred from DocumentHistory.company_id (the document owner).
    """
    history = db.query(DocumentHistory).filter(
        DocumentHistory.document_history_id == version_id
    ).first()
    if not history:
        return {"qualities": [], "activities": [], "found": False}

    ontology = db.query(PCArdlOntology).filter(
        PCArdlOntology.document_history_id == version_id,
        PCArdlOntology.pca_rdl_class_uri == class_uri,
    ).first()
    if not ontology:
        return {"qualities": [], "activities": [], "found": False}

    company_id = history.company_id

    quality_rows = (
        db.query(PCArdlQuality, CompanyMappingQuality)
        .outerjoin(
            CompanyMappingQuality,
            (CompanyMappingQuality.pca_rdl_quality_id == PCArdlQuality.pca_rdl_quality_id)
            & (CompanyMappingQuality.company_id == company_id),
        )
        .filter(PCArdlQuality.pca_rdl_id == ontology.pca_rdl_id)
        .all()
    )

    qualities = [
        {
            "pca_name": q.pca_rdl_quality_name,
            "pca_uri": q.pca_rdl_quality_uri or "-",
            "internal_name": cm.company_mapping_quality_name if cm else None,
            "internal_uri": cm.company_mapping_quality_uri if cm else None,
            "data_type": cm.company_mapping_quality_data_type if cm else None,
            "internal_unit": cm.company_mapping_quality_unit_type if cm else None,
        }
        for q, cm in quality_rows
        if q.pca_rdl_quality_uri
    ]

    activity_rows = (
        db.query(PCArdlPotential, CompanyMappingPotential)
        .outerjoin(
            CompanyMappingPotential,
            (CompanyMappingPotential.pca_rdl_potential_id == PCArdlPotential.pca_rdl_potential_id)
            & (CompanyMappingPotential.company_id == company_id),
        )
        .filter(PCArdlPotential.pca_rdl_id == ontology.pca_rdl_id)
        .all()
    )

    activities = [
        {
            "pca_name": a.pca_rdl_potential_name,
            "pca_uri": a.pca_rdl_potential_uri or "-",
            "internal_name": cm.company_mapping_potential_name if cm else None,
            "internal_uri": cm.company_mapping_potential_uri if cm else None,
            "return_type": cm.company_mapping_potential_return_type if cm else None,
        }
        for a, cm in activity_rows
        if a.pca_rdl_potential_uri
    ]

    return {"qualities": qualities, "activities": activities, "found": True}


@router.get("/export")
async def export_comparison(
    company_ids: List[str] = Query([]),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Export comparison matrix as CSV."""
    if not company_ids:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="At least one company_id is required")
    try:
        csv_data = ComparisonService.get_comparison_export(db, company_ids)
        return StreamingResponse(
            io.StringIO(csv_data),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=comparison_export.csv"},
        )
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
