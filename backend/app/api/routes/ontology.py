from fastapi import APIRouter, Depends, HTTPException, status, Query, File, UploadFile, Form, Request
from fastapi.responses import FileResponse
from typing import Optional, List
from pydantic import BaseModel
import os

from app.api.deps import get_current_user, get_admin_user, get_db
from app.services.ontology_service import OntologyService
from app.services.audit_service import log_audit
from app.models.models import User
from sqlalchemy.orm import Session


class _PropertyItem(BaseModel):
    uri: str
    label: str = ""

class _MappedClassItem(BaseModel):
    classUri: str
    classLabel: str = ""
    qualities: List[_PropertyItem] = []
    activities: List[_PropertyItem] = []

class GenerateOntologyRequest(BaseModel):
    name: str
    mapped_classes: List[_MappedClassItem]

router = APIRouter(prefix="/api/v1/ontology", tags=["Ontology"])


@router.get("/status")
async def get_ontology_status(current_user: User = Depends(get_current_user)):
    """Get the status of the loaded PCA RDL ontology in GraphDB."""
    try:
        return await OntologyService.get_ontology_status()
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to retrieve ontology status")


@router.post("/load")
async def load_ontology(
    request: Request,
    pca_file: UploadFile = File(...),
    source: str = Form(..., description="Source metadata for the ontology"),
    named_graph: str = Form(..., description="Named graph URI for the ontology"),
    current_admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Admin endpoint to load PCA RDL ontology into GraphDB with source and named graph."""
    ip = request.client.host if request.client else None
    try:
        result = await OntologyService.load_pca_rdl_ontology(pca_file, source, named_graph)
        # Refresh cached version in DB after loading new ontology
        try:
            await OntologyService.refresh_pca_rdl_version(db)
        except Exception:
            pass  # Non-critical — version refresh can be retried via /pca-rdl/version
        log_audit(
            db,
            user_id=current_admin.user_id,
            action_type="ONTOLOGY_LOAD",
            entity_type="ontology",
            log_type="success",
            details={"file_name": pca_file.filename},
            ip_address=ip,
        )
        return result
    except Exception as e:
        log_audit(
            db,
            user_id=current_admin.user_id,
            action_type="ONTOLOGY_LOAD",
            entity_type="ontology",
            log_type="error",
            details={"file_name": pca_file.filename, "error": str(e)},
            ip_address=ip,
        )
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to load ontology")


@router.get("/pca-rdl/version")
async def get_pca_rdl_version(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Fetch the current PCA RDL core ontology version from GraphDB and cache it in the DB."""
    try:
        version = await OntologyService.refresh_pca_rdl_version(db)
        return {"pca_rdl_version": version}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to fetch ontology version")


@router.get("/pca-rdl/classes")
async def get_pca_rdl_classes(current_user: User = Depends(get_current_user)):
    """Fetch all PCA RDL equipment classes."""
    try:
        pca_classes = await OntologyService.get_pca_classes()
        return {
            "pca_classes": pca_classes,
            "count": len(pca_classes)
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/pca-rdl/qualities")
async def get_pca_rdl_qualities(
    pca_class_uri: str = Query(..., description="URI of the PCA RDL class"),
    current_user: User = Depends(get_current_user)
):
    """Fetch quality properties for a PCA RDL class."""
    try:
        qualities = await OntologyService.get_pca_qualities(pca_class_uri)
        return {
            "qualities": qualities,
            "count": len(qualities)
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/pca-rdl/activities")
async def get_pca_rdl_activities(
    pca_class_uri: str = Query(..., description="URI of the PCA RDL class"),
    current_user: User = Depends(get_current_user)
):
    """Fetch activity properties for a PCA RDL class."""
    try:
        activities = await OntologyService.get_pca_activities(pca_class_uri)
        return {
            "activities": activities,
            "count": len(activities)
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/named-graphs")
async def get_named_graphs(current_user: User = Depends(get_current_user)):
    """Fetch all named graphs from both repositories, classified as core or custom."""
    try:
        named_graphs = await OntologyService.get_named_graphs()
        return {"named_graphs": named_graphs, "count": len(named_graphs)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/custom-status")
async def get_custom_ontology_status(
    named_graph: str = Query(..., description="URI of the named graph"),
    repository: Optional[str] = Query(None, description="Repository name (defaults to IDO repository)"),
    current_user: User = Depends(get_current_user)
):
    """Get class/quality/activity counts for a custom named graph."""
    try:
        result = await OntologyService.get_custom_ontology_status(named_graph, repository)
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/pca-rdl/all-qualities")
async def get_all_pca_rdl_qualities(current_user: User = Depends(get_current_user)):
    """Fetch all quality subclasses of PhysicalQuantity from the PCA RDL repository."""
    try:
        qualities = await OntologyService.get_all_qualities()
        return {
            "qualities": qualities,
            "count": len(qualities)
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/pca-rdl/all-activities")
async def get_all_pca_rdl_activities(current_user: User = Depends(get_current_user)):
    """Fetch all activity subclasses of Activity from the PCA RDL repository."""
    try:
        activities = await OntologyService.get_all_activities()
        return {
            "activities": activities,
            "count": len(activities)
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/mapped-classes")
async def get_all_mapped_classes(current_user: User = Depends(get_current_user)):
    """Get list of PCA class URIs that already have custom mappings in GraphDB."""
    try:
        class_uris = await OntologyService.get_all_mapped_classes()
        return {"mapped_classes": class_uris, "count": len(class_uris)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/mapped-classes-with-labels")
async def get_all_mapped_classes_with_labels(current_user: User = Depends(get_current_user)):
    """Get PCA class URIs and rdfs:labels for classes that have custom mappings in GraphDB."""
    try:
        classes = await OntologyService.get_all_mapped_classes_with_labels()
        return {"mapped_classes": classes, "count": len(classes)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.get("/class-mappings")
async def get_class_mappings(
    class_uri: str = Query(..., description="URI of the PCA RDL class"),
    current_user: User = Depends(get_current_user)
):
    """Get qualities and activities already mapped for a class in GraphDB."""
    try:
        result = await OntologyService.get_class_mappings(class_uri)
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")


@router.post("/generate")
async def generate_ontology(
    request: Request,
    req: GenerateOntologyRequest,
    current_admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Generate a Turtle ontology file from mapped classes and save it on the server."""
    ip = request.client.host if request.client else None
    if not req.name or not req.name.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Ontology name is required")
    if not req.mapped_classes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="At least one mapped class is required")
    try:
        result = OntologyService.generate_ontology_file(
            ontology_name=req.name.strip(),
            mapped_classes=[c.model_dump() for c in req.mapped_classes],
            created_by_id=current_admin.user_id,
            created_by_name=current_admin.full_name or current_admin.email,
            db=db,
        )
        log_audit(
            db,
            user_id=current_admin.user_id,
            action_type="ONTOLOGY_GENERATE",
            entity_type="ontology",
            log_type="success",
            entity_id=result.get("file_id"),
            details={"ontology_name": req.name.strip()},
            ip_address=ip,
        )
        return result
    except Exception as e:
        log_audit(
            db,
            user_id=current_admin.user_id,
            action_type="ONTOLOGY_GENERATE",
            entity_type="ontology",
            log_type="error",
            details={"ontology_name": req.name.strip(), "error": str(e)},
            ip_address=ip,
        )
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to generate ontology: {str(e)}")


@router.get("/download/{file_id}")
async def download_ontology_file(
    request: Request,
    file_id: str,
    current_admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    """Download a previously generated ontology .ttl file by its ID."""
    ip = request.client.host if request.client else None
    record = OntologyService.get_ontology_file(file_id, db)
    if not record:
        log_audit(
            db,
            user_id=current_admin.user_id,
            action_type="ONTOLOGY_DOWNLOAD",
            entity_type="ontology",
            log_type="error",
            details={"file_name": record.filename, "error": "Ontology file not found"},
            ip_address=ip,
        )
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ontology file not found")
    if not os.path.exists(record.file_path):
        log_audit(
            db,
            user_id=current_admin.user_id,
            action_type="ONTOLOGY_DOWNLOAD",
            entity_type="ontology",
            log_type="error",
            details={"file_name": record.filename, "error": "File no longer exists on server"},
            ip_address=ip,
        )
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File no longer exists on server")
    log_audit(
        db,
        user_id=current_admin.user_id,
        action_type="ONTOLOGY_DOWNLOAD",
        entity_type="ontology",
        log_type="success",
        entity_id=file_id,
        details={"file_name": record.file_name},
        ip_address=ip,
    )
    return FileResponse(
        path=record.file_path,
        filename=record.file_name,
        media_type="text/turtle",
    )


@router.get("/files")
async def list_ontology_files(
    skip: int = 0,
    limit: int = 10,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_admin_user),
):
    """List previously generated ontology files, newest first."""
    from app.models.models import OntologyFile
    from sqlalchemy import desc as _desc
    total = db.query(OntologyFile).count()
    files = (
        db.query(OntologyFile)
        .order_by(_desc(OntologyFile.created_at))
        .offset(skip)
        .limit(limit)
        .all()
    )
    return {
        "total": total,
        "files": [
            {
                "file_id": f.file_id,
                "file_name": f.file_name,
                "created_at": f.created_at.isoformat() if f.created_at else None,
                "created_by_name": f.created_by_name,
            }
            for f in files
        ],
    }


@router.post("/verify-uris")
async def verify_uris(
    uris: list = None,
    current_user: User = Depends(get_current_user)
):
    if not uris:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="uris list is required")
    try:
        results = await OntologyService.verify_uris(uris)
        return {
            "verification_results": results,
            "verified_count": sum(1 for v in results.values() if v),
            "unverified_count": sum(1 for v in results.values() if not v)
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")
