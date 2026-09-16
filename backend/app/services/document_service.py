from sqlalchemy.orm import Session
from sqlalchemy import desc
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timedelta
from fastapi import HTTPException, status
from typing import Optional, List, Dict, Any
import logging

from app.models.models import (
    Document, DocumentHistory, User, Company,
    PCArdlOntology, PCArdlQuality, PCArdlPotential,
    CompanyMappingQuality, CompanyMappingPotential,
)
from app.services.audit_service import log_audit
from app.shared.time_utils import utcnow

logger = logging.getLogger(__name__)


class DocumentService:
    """Service for document management."""

    @staticmethod
    def _build_document_response(db: Session, doc: Document) -> Dict[str, Any]:
        """Build a DocumentResponse-compatible dict from an ORM Document object."""
        author = db.query(User).filter(User.user_id == doc.create_by).first()
        company = db.query(Company).filter(Company.company_id == doc.company_id).first()
        return {
            "document_id": doc.document_id,
            "document_name": doc.document_name,
            "current_version": doc.document_version_latest,
            "last_modified": doc.update_dt.isoformat() if doc.update_dt else None,
            "company_name": company.company_name if company else None,
            "author_name": author.full_name or author.email if author else None,
            "status": doc.status,
        }

    @staticmethod
    def _build_content_json(
        document_name: str,
        new_version: str,
        previous_version: Optional[str],
        sections: List[Dict[str, Any]],
        company_id: str,
        company_name: str,
        author_name: str,
        ontology_version: str,
        db: Optional[Session] = None,
    ) -> Dict[str, Any]:
        """Transform frontend sections into the canonical storage JSON format.

        When db is provided, enriches each quality/activity with mappings from
        all other companies found in the normalized tables.
        """
        ontology_data = []

        for section in sections:
            pca_class = section.get("pcaClass") or {}
            class_uri = pca_class.get("classUri") if isinstance(pca_class, dict) else None
            class_label = pca_class.get("classLabel") if isinstance(pca_class, dict) else None

            if not class_uri and not class_label:
                continue

            qualities_data = []
            for q in section.get("qualities", []):
                quality_uri = q.get("pcaUri") or None
                uom_label = q.get("uomLabel") or ""
                uom_symbol = q.get("uomSymbol") or ""
                if uom_label and uom_symbol:
                    unit_str = f"{uom_label} ({uom_symbol})"
                else:
                    unit_str = uom_label or uom_symbol or None

                company_mappings = []
                if q.get("internalName"):
                    company_mappings.append({
                        "company_id": str(company_id),
                        "company_name": company_name,
                        "company_mapping_quality_name": q.get("internalName", ""),
                        "company_mapping_quality_uri": q.get("internalUri") or None,
                        "company_mapping_quality_data_type": q.get("dataType") or None,
                        "company_mapping_quality_unit": q.get("internalUnit") or None,
                    })

                if not quality_uri:
                    # Custom (user-added) item — use "-" sentinel for PCA fields
                    qualities_data.append({
                        "pca_rdl_quality_name": q.get("pcaName") or "-",
                        "pca_rdl_quality_uri": "-",
                        "unit": unit_str or "-",
                        "symbol": q.get("symbol") or None,
                        "company_mapping_quality": company_mappings,
                    })
                    continue

                # PCA-linked: enrich with other companies' mappings (all versions, deduplicated)
                if db and quality_uri:
                    quality_id_list = [
                        row.pca_rdl_quality_id
                        for row in db.query(PCArdlQuality.pca_rdl_quality_id).filter(
                            PCArdlQuality.pca_rdl_quality_uri == quality_uri
                        ).all()
                    ]
                    if quality_id_list:
                        other_rows = (
                            db.query(CompanyMappingQuality, Company)
                            .join(Company, CompanyMappingQuality.company_id == Company.company_id)
                            .filter(
                                CompanyMappingQuality.pca_rdl_quality_id.in_(quality_id_list),
                                CompanyMappingQuality.company_id != company_id,
                            )
                            .order_by(CompanyMappingQuality.create_dt.desc(), CompanyMappingQuality.company_mapping_quality_id.desc())
                            .all()
                        )
                        seen_companies: set = set()
                        for cm, comp in other_rows:
                            if comp.company_id not in seen_companies:
                                seen_companies.add(comp.company_id)
                                company_mappings.append({
                                    "company_id": str(comp.company_id),
                                    "company_name": comp.company_name,
                                    "company_mapping_quality_name": cm.company_mapping_quality_name,
                                    "company_mapping_quality_uri": cm.company_mapping_quality_uri,
                                    "company_mapping_quality_data_type": cm.company_mapping_quality_data_type,
                                    "company_mapping_quality_unit": cm.company_mapping_quality_unit_type,
                                })

                qualities_data.append({
                    "pca_rdl_quality_name": q.get("pcaName", ""),
                    "pca_rdl_quality_uri": quality_uri,
                    "unit": unit_str,
                    "symbol": q.get("symbol") or None,
                    "company_mapping_quality": company_mappings,
                })

            activities_data = []
            for a in section.get("activities", []):
                activity_uri = a.get("pcaUri") or None

                company_mappings = []
                if a.get("internalName"):
                    company_mappings.append({
                        "company_id": str(company_id),
                        "company_name": company_name,
                        "company_mapping_potential_name": a.get("internalName", ""),
                        "company_mapping_potential_uri": a.get("internalUri") or None,
                        "company_mapping_potential_return_type": a.get("returnType") or None,
                    })

                if not activity_uri:
                    # Custom (user-added) item — use "-" sentinel for PCA fields
                    activities_data.append({
                        "pca_rdl_function_name": a.get("pcaName") or "-",
                        "pca_rdl_function_uri": "-",
                        "company_mapping_potential": company_mappings,
                    })
                    continue

                # PCA-linked: enrich with other companies' mappings (all versions, deduplicated)
                if db and activity_uri:
                    potential_id_list = [
                        row.pca_rdl_potential_id
                        for row in db.query(PCArdlPotential.pca_rdl_potential_id).filter(
                            PCArdlPotential.pca_rdl_potential_uri == activity_uri
                        ).all()
                    ]
                    if potential_id_list:
                        other_rows = (
                            db.query(CompanyMappingPotential, Company)
                            .join(Company, CompanyMappingPotential.company_id == Company.company_id)
                            .filter(
                                CompanyMappingPotential.pca_rdl_potential_id.in_(potential_id_list),
                                CompanyMappingPotential.company_id != company_id,
                            )
                            .order_by(CompanyMappingPotential.create_dt.desc(), CompanyMappingPotential.company_mapping_potential_id.desc())
                            .all()
                        )
                        seen_companies_p: set = set()
                        for cm, comp in other_rows:
                            if comp.company_id not in seen_companies_p:
                                seen_companies_p.add(comp.company_id)
                                company_mappings.append({
                                    "company_id": str(comp.company_id),
                                    "company_name": comp.company_name,
                                    "company_mapping_potential_name": cm.company_mapping_potential_name,
                                    "company_mapping_potential_uri": cm.company_mapping_potential_uri,
                                    "company_mapping_potential_return_type": cm.company_mapping_potential_return_type,
                                })

                activities_data.append({
                    "pca_rdl_function_name": a.get("pcaName", ""),
                    "pca_rdl_function_uri": activity_uri,
                    "company_mapping_potential": company_mappings,
                })

            ontology_data.append({
                "PCA_RDL_Class": class_label or class_uri,
                "PCA_RDL_Class_URI": class_uri,
                "Mapped_Data": {
                    "Quality": qualities_data,
                    "Activities": activities_data,
                },
            })

        return {
            "Title": document_name,
            "Version": new_version,
            "Ontologydata": ontology_data,
            "Metadata": {
                "created_by": author_name,
                "created_date": utcnow().isoformat(),
                "ontology_version": ontology_version,
                "previous_version": previous_version,
            },
        }

    @staticmethod
    def _insert_versioned_ontology_data(
        db: Session,
        sections: List[Dict[str, Any]],
        company_id: str,
        user_id: str,
        ontology_version: str,
        history_id: str,
    ) -> None:
        """Insert version-scoped normalized rows for a single document version.

        Each save creates fresh pca_rdl_ontology / quality / potential / mapping rows
        tied to history_id. Custom items (no PCA URI) get a '-' sentinel quality row
        so company mappings can still be stored and foreign-keyed correctly.
        Validation is set to 'valid' automatically for all rows.
        """
        for section in sections:
            pca_class = section.get("pcaClass") or {}
            class_uri = pca_class.get("classUri") if isinstance(pca_class, dict) else None
            class_label = pca_class.get("classLabel") if isinstance(pca_class, dict) else None

            if not class_uri:
                continue

            # Always INSERT a fresh ontology row per version (scoped by history_id)
            pca_rdl = PCArdlOntology(
                document_history_id=history_id,
                pca_rdl_class=class_label or class_uri,
                pca_rdl_class_uri=class_uri,
                pca_rdl_ontology_version=ontology_version,
                create_by=user_id,
            )
            db.add(pca_rdl)
            db.flush()

            # Process qualities — both PCA-linked and custom
            for q in section.get("qualities", []):
                quality_uri = (q.get("pcaUri") or "").strip() or None
                quality_name = (q.get("pcaName") or "").strip()
                is_custom = not quality_uri

                pca_quality = PCArdlQuality(
                    pca_rdl_id=pca_rdl.pca_rdl_id,
                    pca_rdl_quality_name="-" if is_custom else (quality_name or quality_uri),
                    pca_rdl_quality_uri=None if is_custom else quality_uri,
                    pca_rdl_quality_unit_type=q.get("uomSymbol") or q.get("uom") or None,
                    create_by=user_id,
                )
                db.add(pca_quality)
                db.flush()

                internal_name = (q.get("internalName") or "").strip()
                if not internal_name:
                    continue

                db.add(CompanyMappingQuality(
                    pca_rdl_quality_id=pca_quality.pca_rdl_quality_id,
                    company_id=company_id,
                    company_mapping_quality_name=internal_name,
                    company_mapping_quality_uri=q.get("internalUri") or None,
                    company_mapping_quality_data_type=q.get("dataType") or None,
                    company_mapping_quality_unit_type=q.get("internalUnit") or None,
                    validation_status="valid",
                    create_by=user_id,
                ))

            # Process activities (potentials) — both PCA-linked and custom
            for a in section.get("activities", []):
                activity_uri = (a.get("pcaUri") or "").strip() or None
                activity_name = (a.get("pcaName") or "").strip()
                is_custom = not activity_uri

                pca_potential = PCArdlPotential(
                    pca_rdl_id=pca_rdl.pca_rdl_id,
                    pca_rdl_potential_name="-" if is_custom else (activity_name or activity_uri),
                    pca_rdl_potential_uri=None if is_custom else activity_uri,
                    create_by=user_id,
                )
                db.add(pca_potential)
                db.flush()

                internal_name = (a.get("internalName") or "").strip()
                if not internal_name:
                    continue

                db.add(CompanyMappingPotential(
                    pca_rdl_potential_id=pca_potential.pca_rdl_potential_id,
                    company_id=company_id,
                    company_mapping_potential_name=internal_name,
                    company_mapping_potential_uri=a.get("internalUri") or None,
                    company_mapping_potential_return_type=a.get("returnType") or None,
                    validation_status="valid",
                    create_by=user_id,
                ))

            db.flush()

    @staticmethod
    def create_document(
        db: Session,
        document_name: str,
        company_id: str,
        user_id: str,
        ontology_version: str = "1.0"
    ) -> Dict[str, Any]:
        """Create a new document. create_by is always set to the authenticated user_id."""
        exists = db.query(Document).filter(
            Document.company_id == company_id,
            Document.document_name.ilike(document_name)
        ).first()
        if exists:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A document with this name already exists."
            )
        try:
            document = Document(
                company_id=company_id,
                document_name=document_name,
                create_by=user_id,
            )

            db.add(document)
            try:
                db.commit()
            except IntegrityError:
                db.rollback()
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="A document with this name already exists."
                )

            db.refresh(document)

            version = DocumentHistory(
                document_id=document.document_id,
                company_id=company_id,
                document_version="1.0",
                content_json={
                    "Title": document_name,
                    "Version": "1.0",
                    "Ontologydata": [],
                    "Metadata": {
                        "created_by": None,
                        "created_date": utcnow().isoformat(),
                        "ontology_version": ontology_version,
                        "previous_version": None,
                    },
                },
                ontology_version=ontology_version,
                create_by=user_id,
            )

            db.add(version)
            db.commit()

            log_audit(
                db,
                user_id=user_id,
                action_type="DOCUMENT_CREATE",
                entity_type="document",
                log_type="success",
                entity_id=document.document_id,
                details={"document_name": document_name},
                ip_address=None,
            )

            logger.info(f"Document created: {document.document_id}")
            return DocumentService._build_document_response(db, document)
        except HTTPException:
            raise
        except Exception as e:
            db.rollback()
            logger.error(f"Error creating document: {e}")
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")

    @staticmethod
    def get_documents(
        db: Session,
        company_id: str,
        skip: int = 0,
        limit: int = 20,
        status_filter: Optional[str] = None,
        search: Optional[str] = None,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Get paginated list of documents for a company."""
        query = None
        if company_id is None:
            query = db.query(Document).filter(Document.status == "active")
        else:
            query = db.query(Document).filter(
                Document.company_id == company_id,
                Document.status == "active"
            )

        if status_filter:
            query = query.filter(Document.status == status_filter)

        if search:
            query = query.filter(Document.document_name.ilike(f"%{search}%"))

        if from_date:
            try:
                from_dt = datetime.fromisoformat(from_date)
                query = query.filter(Document.update_dt >= from_dt)
            except ValueError:
                logger.warning(f"Invalid from_date passed to document listing: {from_date}")

        if to_date:
            try:
                to_dt = datetime.fromisoformat(to_date) + timedelta(days=1)
                query = query.filter(Document.update_dt < to_dt)
            except ValueError:
                logger.warning(f"Invalid to_date passed to document listing: {to_date}")

        total = query.count()
        documents = (
            query.order_by(desc(Document.update_dt), Document.document_id)
            .offset(skip).limit(limit).all()
        )

        result = []
        for doc in documents:
            author = db.query(User).filter(User.user_id == doc.create_by).first()
            company = db.query(Company).filter(Company.company_id == doc.company_id).first()

            result.append({
                "document_id": doc.document_id,
                "document_name": doc.document_name,
                "current_version": doc.document_version_latest,
                "last_modified": doc.update_dt.isoformat() if doc.update_dt else None,
                "company_name": company.company_name if company else None,
                "author_name": author.full_name or author.email if author else None,
                "status": doc.status
            })

        return {
            "documents": result,
            "total": total,
            "page": skip // limit if limit else 0,
            "limit": limit
        }

    @staticmethod
    def get_document(db: Session, document_id: str) -> Optional[Dict[str, Any]]:
        """Get a single document by ID."""
        doc = db.query(Document).filter(
            Document.document_id == document_id,
            Document.status == "active",
        ).first()
        if not doc:
            return None
        return DocumentService._build_document_response(db, doc)

    @staticmethod
    def get_document_versions(db: Session, document_id: str) -> List[Dict[str, Any]]:
        """Get all versions of a document."""
        rows = (
            db.query(DocumentHistory, User, Company)
            .outerjoin(User, User.user_id == DocumentHistory.create_by)
            .outerjoin(Company, Company.company_id == DocumentHistory.company_id)
            .filter(DocumentHistory.document_id == document_id)
            .order_by(desc(DocumentHistory.create_dt), DocumentHistory.document_history_id)
            .all()
        )

        result = []
        for version, author, company in rows:
            result.append({
                "document_history_id": version.document_history_id,
                "version": version.document_version,
                "company_name": company.company_name if company else None,
                "author_name": (author.full_name or author.email) if author else None,
                "created_dt": version.create_dt.isoformat(),
                "ontology_version": version.ontology_version,
                "previous_history_id": version.previous_history_id
            })

        return result

    @staticmethod
    def get_document_version(db: Session, document_id: str, version_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific document version snapshot."""
        version = db.query(DocumentHistory).filter(
            DocumentHistory.document_id == document_id,
            (DocumentHistory.document_history_id == version_id) | (DocumentHistory.document_version == version_id)
        ).first()

        if not version:
            return None

        author = db.query(User).filter(User.user_id == version.create_by).first()
        company = db.query(Company).filter(Company.company_id == version.company_id).first()

        return {
            "document_history_id": version.document_history_id,
            "version": version.document_version,
            "company_name": company.company_name if company else None,
            "author_name": author.full_name or author.email if author else None,
            "created_dt": version.create_dt.isoformat(),
            "ontology_version": version.ontology_version,
            "previous_history_id": version.previous_history_id,
            "content_json": version.content_json,
        }

    @staticmethod
    def _canonical_to_sections(content_json: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Convert canonical Ontologydata format to internal sections format for DB upsert."""
        sections = []
        for item in content_json.get("Ontologydata", []):
            class_uri = item.get("PCA_RDL_Class_URI")
            class_label = item.get("PCA_RDL_Class")
            qualities = []
            for q in item.get("Mapped_Data", {}).get("Quality", []):
                cm_list = q.get("company_mapping_quality") or []
                cm = cm_list[0] if cm_list else {}
                raw_uri = q.get("pca_rdl_quality_uri") or ""
                qualities.append({
                    "pcaName": q.get("pca_rdl_quality_name", ""),
                    "pcaUri": "" if raw_uri == "-" else raw_uri,
                    "uomSymbol": q.get("unit") or "",
                    "symbol": q.get("symbol") or "",
                    "uom": q.get("uom") or "",
                    "uomLabel": q.get("uomLabel") or "",
                    "internalName": cm.get("company_mapping_quality_name", ""),
                    "internalUri": cm.get("company_mapping_quality_uri") or "",
                    "internalUnit": cm.get("company_mapping_quality_unit") or "",
                    "dataType": cm.get("company_mapping_quality_data_type") or "",
                })
            activities = []
            raw_activities = item.get("Mapped_Data", {}).get("Activities") \
                or item.get("Mapped_Data", {}).get("Potential") or []
            for a in raw_activities:
                cm_list = a.get("company_mapping_potential") or []
                cm = cm_list[0] if cm_list else {}
                raw_uri = a.get("pca_rdl_function_uri") or ""
                activities.append({
                    "pcaName": a.get("pca_rdl_function_name", ""),
                    "pcaUri": "" if raw_uri == "-" else raw_uri,
                    "internalName": cm.get("company_mapping_potential_name", ""),
                    "internalUri": cm.get("company_mapping_potential_uri") or "",
                    "returnType": cm.get("company_mapping_potential_return_type") or "",
                })
            sections.append({
                "pcaClass": {"classUri": class_uri, "classLabel": class_label},
                "qualities": qualities,
                "activities": activities,
            })
        return sections

    @staticmethod
    def _build_content_json_from_db(
        db: Session,
        version: "DocumentHistory",
        company_id: str,
    ) -> Dict[str, Any]:
        """Rebuild canonical JSON for a specific version using version-scoped normalized rows.

        PCA-linked qualities/activities: aggregate all companies' latest mappings across
        all version rows with the same URI (cross-company enrichment).
        Custom items (null URI): load from this version's scoped company mapping rows,
        matched by internal name; fall back to stored snapshot if DB rows not found.
        """
        stored = version.content_json or {}

        # Load version-scoped ontology rows → class_uri → ORM row
        onto_rows = db.query(PCArdlOntology).filter(
            PCArdlOntology.document_history_id == version.document_history_id
        ).all()
        onto_map: Dict[str, Any] = {row.pca_rdl_class_uri: row for row in onto_rows}

        ontology_data = []
        for item in stored.get("Ontologydata", []):
            class_uri = item.get("PCA_RDL_Class_URI")
            onto_row = onto_map.get(class_uri)

            qualities_data = []
            for q_snap in item.get("Mapped_Data", {}).get("Quality", []):
                quality_uri = q_snap.get("pca_rdl_quality_uri")
                is_custom = not quality_uri or quality_uri == "-"

                if not is_custom:
                    # Cross-company: all versions' quality rows with this URI
                    quality_id_list = [
                        row.pca_rdl_quality_id
                        for row in db.query(PCArdlQuality.pca_rdl_quality_id).filter(
                            PCArdlQuality.pca_rdl_quality_uri == quality_uri
                        ).all()
                    ]
                    all_maps = (
                        db.query(CompanyMappingQuality, Company)
                        .join(Company, CompanyMappingQuality.company_id == Company.company_id)
                        .filter(CompanyMappingQuality.pca_rdl_quality_id.in_(quality_id_list))
                        .order_by(CompanyMappingQuality.create_dt.desc(), CompanyMappingQuality.company_mapping_quality_id.desc())
                        .all()
                    ) if quality_id_list else []
                    seen: Dict[str, Any] = {}
                    for cm, comp in all_maps:
                        if comp.company_id not in seen:
                            seen[comp.company_id] = (cm, comp)
                    mapping_entries = [{
                        "company_id": str(comp.company_id),
                        "company_name": comp.company_name,
                        "company_mapping_quality_name": cm.company_mapping_quality_name,
                        "company_mapping_quality_uri": cm.company_mapping_quality_uri,
                        "company_mapping_quality_data_type": cm.company_mapping_quality_data_type,
                        "company_mapping_quality_unit": cm.company_mapping_quality_unit_type,
                    } for cm, comp in seen.values()]
                else:
                    # Custom item: look up version-scoped null-URI quality rows by internal name
                    mapping_entries = q_snap.get("company_mapping_quality", [])
                    if onto_row:
                        snap_iname = ((q_snap.get("company_mapping_quality") or [{}])[0]
                                      .get("company_mapping_quality_name", ""))
                        for qr in onto_row.qualities:
                            if qr.pca_rdl_quality_uri is not None:
                                continue
                            db_maps = (
                                db.query(CompanyMappingQuality, Company)
                                .join(Company, CompanyMappingQuality.company_id == Company.company_id)
                                .filter(
                                    CompanyMappingQuality.pca_rdl_quality_id == qr.pca_rdl_quality_id,
                                    CompanyMappingQuality.company_mapping_quality_name == snap_iname,
                                )
                                .all()
                            )
                            if db_maps:
                                mapping_entries = [{
                                    "company_id": str(comp.company_id),
                                    "company_name": comp.company_name,
                                    "company_mapping_quality_name": cm.company_mapping_quality_name,
                                    "company_mapping_quality_uri": cm.company_mapping_quality_uri,
                                    "company_mapping_quality_data_type": cm.company_mapping_quality_data_type,
                                    "company_mapping_quality_unit": cm.company_mapping_quality_unit_type,
                                } for cm, comp in db_maps]
                                break

                qualities_data.append({
                    "pca_rdl_quality_name": q_snap.get("pca_rdl_quality_name", ""),
                    "pca_rdl_quality_uri": quality_uri,
                    "unit": q_snap.get("unit"),
                    "symbol": q_snap.get("symbol"),
                    "company_mapping_quality": mapping_entries,
                })

            raw_activities = (
                item.get("Mapped_Data", {}).get("Activities")
                or item.get("Mapped_Data", {}).get("Potential") or []
            )
            activities_data = []
            for a_snap in raw_activities:
                potential_uri = a_snap.get("pca_rdl_function_uri")
                is_custom = not potential_uri or potential_uri == "-"

                if not is_custom:
                    potential_id_list = [
                        row.pca_rdl_potential_id
                        for row in db.query(PCArdlPotential.pca_rdl_potential_id).filter(
                            PCArdlPotential.pca_rdl_potential_uri == potential_uri
                        ).all()
                    ]
                    all_maps = (
                        db.query(CompanyMappingPotential, Company)
                        .join(Company, CompanyMappingPotential.company_id == Company.company_id)
                        .filter(CompanyMappingPotential.pca_rdl_potential_id.in_(potential_id_list))
                        .order_by(CompanyMappingPotential.create_dt.desc(), CompanyMappingPotential.company_mapping_potential_id.desc())
                        .all()
                    ) if potential_id_list else []
                    seen_p: Dict[str, Any] = {}
                    for cm, comp in all_maps:
                        if comp.company_id not in seen_p:
                            seen_p[comp.company_id] = (cm, comp)
                    mapping_entries = [{
                        "company_id": str(comp.company_id),
                        "company_name": comp.company_name,
                        "company_mapping_potential_name": cm.company_mapping_potential_name,
                        "company_mapping_potential_uri": cm.company_mapping_potential_uri,
                        "company_mapping_potential_return_type": cm.company_mapping_potential_return_type,
                    } for cm, comp in seen_p.values()]
                else:
                    mapping_entries = a_snap.get("company_mapping_potential", [])
                    if onto_row:
                        snap_iname = ((a_snap.get("company_mapping_potential") or [{}])[0]
                                      .get("company_mapping_potential_name", ""))
                        for pr in onto_row.potentials:
                            if pr.pca_rdl_potential_uri is not None:
                                continue
                            db_maps = (
                                db.query(CompanyMappingPotential, Company)
                                .join(Company, CompanyMappingPotential.company_id == Company.company_id)
                                .filter(
                                    CompanyMappingPotential.pca_rdl_potential_id == pr.pca_rdl_potential_id,
                                    CompanyMappingPotential.company_mapping_potential_name == snap_iname,
                                )
                                .all()
                            )
                            if db_maps:
                                mapping_entries = [{
                                    "company_id": str(comp.company_id),
                                    "company_name": comp.company_name,
                                    "company_mapping_potential_name": cm.company_mapping_potential_name,
                                    "company_mapping_potential_uri": cm.company_mapping_potential_uri,
                                    "company_mapping_potential_return_type": cm.company_mapping_potential_return_type,
                                } for cm, comp in db_maps]
                                break

                activities_data.append({
                    "pca_rdl_function_name": a_snap.get("pca_rdl_function_name", ""),
                    "pca_rdl_function_uri": potential_uri,
                    "company_mapping_potential": mapping_entries,
                })

            ontology_data.append({
                "PCA_RDL_Class": item.get("PCA_RDL_Class", ""),
                "PCA_RDL_Class_URI": class_uri,
                "Mapped_Data": {
                    "Quality": qualities_data,
                    "Activities": activities_data,
                },
            })

        return {
            "Title": stored.get("Title", ""),
            "Version": stored.get("Version", ""),
            "Ontologydata": ontology_data,
            "Metadata": stored.get("Metadata", {}),
        }

    @staticmethod
    def get_latest_document_version(db: Session, document_id: str, company_id: str) -> Optional[Dict[str, Any]]:
        """Get the latest version rebuilt from normalized tables for the given company."""
        latest = db.query(DocumentHistory).filter(
            DocumentHistory.document_id == document_id
        ).order_by(desc(DocumentHistory.create_dt), desc(DocumentHistory.document_history_id)).first()

        if not latest:
            return None

        author = db.query(User).filter(User.user_id == latest.create_by).first()
        doc_company = db.query(Company).filter(Company.company_id == latest.company_id).first()

        return {
            "document_history_id": latest.document_history_id,
            "version": latest.document_version,
            "company_name": doc_company.company_name if doc_company else None,
            "author_name": (author.full_name or author.email) if author else None,
            "created_dt": latest.create_dt.isoformat(),
            "ontology_version": latest.ontology_version,
            "previous_history_id": latest.previous_history_id,
            "content_json": DocumentService._build_content_json_from_db(db, latest, company_id),
        }

    @staticmethod
    def save_document_version(
        db: Session,
        document_id: str,
        company_id: str,
        user_id: str,
        content_json: Dict[str, Any],
        ontology_version: str = "1.0",
        commit: bool = True
    ) -> DocumentHistory:
        """Save a new document version and upsert normalized ontology/mapping tables."""
        document = db.query(Document).filter(Document.document_id == document_id).first()
        if not document:
            raise ValueError(f"Document {document_id} not found")

        if document.company_id != company_id:
            raise PermissionError("Access denied to document")

        # Resolve author and company info for the JSON payload
        author = db.query(User).filter(User.user_id == user_id).first()
        company = db.query(Company).filter(Company.company_id == company_id).first()
        author_name = (author.full_name or author.email) if author else user_id
        company_name = company.company_name if company else company_id

        latest = db.query(DocumentHistory).filter(
            DocumentHistory.document_id == document_id
        ).order_by(desc(DocumentHistory.create_dt), desc(DocumentHistory.document_history_id)).first()

        if latest:
            version_parts = latest.document_version.split(".")
            new_version = f"{int(version_parts[0]) + 1}.0"
            previous_history_id = latest.document_history_id
            previous_version = latest.document_version
        else:
            new_version = "1.0"
            previous_history_id = None
            previous_version = None

        # Support canonical format (Ontologydata) or legacy format (sections)
        if "Ontologydata" in content_json:
            sections = DocumentService._canonical_to_sections(content_json)
        else:
            sections = content_json.get("sections") or []

        try:
            # Step 1: create DocumentHistory with a placeholder so we get document_history_id
            version = DocumentHistory(
                document_id=document_id,
                company_id=company_id,
                document_version=new_version,
                previous_history_id=previous_history_id,
                content_json={"Title": document.document_name, "Version": new_version, "Ontologydata": []},
                ontology_version=ontology_version,
                create_by=user_id,
            )
            db.add(version)
            db.flush()  # resolves document_history_id

            # Step 2: insert version-scoped normalized rows (now that history_id is known)
            DocumentService._insert_versioned_ontology_data(
                db=db,
                sections=sections,
                company_id=company_id,
                user_id=user_id,
                ontology_version=ontology_version,
                history_id=version.document_history_id,
            )
            db.flush()

            # Step 3: build canonical JSON — current company's rows are now in DB,
            # so cross-company enrichment query captures them for other companies
            structured_json = DocumentService._build_content_json(
                document_name=document.document_name,
                new_version=new_version,
                previous_version=previous_version,
                sections=sections,
                company_id=company_id,
                company_name=company_name,
                author_name=author_name,
                ontology_version=ontology_version,
                db=db,
            )

            # Step 4: update history record with final content
            version.content_json = structured_json

            document.document_version_latest = new_version
            document.update_dt = utcnow()
            document.update_by = user_id

            if commit:
                db.commit()
                db.refresh(version)
            else:
                db.flush()

            log_audit(
                db,
                user_id=user_id,
                action_type="DOCUMENT_UPDATE",
                entity_type="document",
                log_type="success",
                entity_id=document.document_id,
                details={"document_name": document.document_name, "new_version": new_version},
                ip_address=None,
            )

            logger.info(f"Document version saved: {document_id} v{new_version}")
            return version

        except Exception as e:
            if commit:
                db.rollback()
            log_audit(
                db,
                user_id=user_id,
                action_type="DOCUMENT_UPDATE",
                entity_type="document",
                log_type="error",
                entity_id=document.document_id,
                details={"document_name": document.document_name, "error": str(e)},
                ip_address=None,
            )
            logger.error(f"Error saving document version: {e}")
            raise

    @staticmethod
    def build_export_json(db: Session, version: "DocumentHistory") -> Dict[str, Any]:
        """Return the canonical export format for a document version.

        Built entirely from the version-scoped normalised tables, joined to the
        exporting company's mapping rows only — no peer-company data, no
        content_json.
        """
        company_id = version.company_id

        classes = (
            db.query(PCArdlOntology)
            .filter(PCArdlOntology.document_history_id == version.document_history_id)
            .order_by(PCArdlOntology.create_dt, PCArdlOntology.pca_rdl_id)
            .all()
        )

        ontology_data = []
        for pca_class in classes:
            quality_rows = (
                db.query(PCArdlQuality, CompanyMappingQuality)
                .outerjoin(
                    CompanyMappingQuality,
                    (CompanyMappingQuality.pca_rdl_quality_id == PCArdlQuality.pca_rdl_quality_id)
                    & (CompanyMappingQuality.company_id == company_id),
                )
                .filter(PCArdlQuality.pca_rdl_id == pca_class.pca_rdl_id)
                .order_by(PCArdlQuality.create_dt, PCArdlQuality.pca_rdl_quality_id)
                .all()
            )

            qualities = []
            for pca_quality, cm in quality_rows:
                quality_entry = {
                    "pca_rdl_quality_name": pca_quality.pca_rdl_quality_name,
                    "pca_rdl_quality_uri": pca_quality.pca_rdl_quality_uri,
                    "data_type": cm.company_mapping_quality_data_type if cm else None,
                    "unit": pca_quality.pca_rdl_quality_unit_type,
                }
                if pca_quality.pca_rdl_quality_uri is None and cm is not None:
                    quality_entry["custom_mapped_data"] = {
                        "company_mapping_quality_name": cm.company_mapping_quality_name,
                        "company_mapping_quality_uri": cm.company_mapping_quality_uri,
                        "company_mapping_quality_data_type": cm.company_mapping_quality_data_type,
                    }
                qualities.append(quality_entry)

            potential_rows = (
                db.query(PCArdlPotential, CompanyMappingPotential)
                .outerjoin(
                    CompanyMappingPotential,
                    (CompanyMappingPotential.pca_rdl_potential_id == PCArdlPotential.pca_rdl_potential_id)
                    & (CompanyMappingPotential.company_id == company_id),
                )
                .filter(PCArdlPotential.pca_rdl_id == pca_class.pca_rdl_id)
                .order_by(PCArdlPotential.create_dt, PCArdlPotential.pca_rdl_potential_id)
                .all()
            )

            potentials = []
            for pca_potential, cm in potential_rows:
                potential_entry = {
                    "pca_rdl_function_name": pca_potential.pca_rdl_potential_name,
                    "pca_rdl_function_uri": pca_potential.pca_rdl_potential_uri,
                    "return_type": cm.company_mapping_potential_return_type if cm else None,
                }
                if pca_potential.pca_rdl_potential_uri is None and cm is not None:
                    potential_entry["custom_mapped_data"] = {
                        "company_mapping_potential_name": cm.company_mapping_potential_name,
                        "company_mapping_potential_uri": cm.company_mapping_potential_uri,
                        "company_mapping_potential_return_type": cm.company_mapping_potential_return_type,
                    }
                potentials.append(potential_entry)

            ontology_data.append({
                "PCA_RDL_Class": pca_class.pca_rdl_class,
                "PCA_RDL_Class_URI": pca_class.pca_rdl_class_uri,
                "Mapped_Data": {
                    "Quality": qualities,
                    "Potential": potentials,
                },
            })

        document = db.query(Document).filter(Document.document_id == version.document_id).first()
        author = db.query(User).filter(User.user_id == version.create_by).first()
        previous_version = None
        if version.previous_history_id:
            previous = db.query(DocumentHistory).filter(
                DocumentHistory.document_history_id == version.previous_history_id
            ).first()
            previous_version = previous.document_version if previous else None

        return {
            "Title": document.document_name if document else "",
            "Version": version.document_version,
            "Ontologydata": ontology_data,
            "Metadata": {
                "created_by": (author.full_name or author.email) if author else None,
                "created_date": version.create_dt.isoformat() if version.create_dt else None,
                "ontology_version": version.ontology_version,
                "previous_version": previous_version,
            },
        }

    @staticmethod
    def get_export_json(db: Session, document_id: str, version_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Fetch a version and return the export-format JSON."""
        if version_id:
            version = db.query(DocumentHistory).filter(
                DocumentHistory.document_id == document_id,
                (DocumentHistory.document_history_id == version_id)
                | (DocumentHistory.document_version == version_id),
            ).first()
        else:
            version = db.query(DocumentHistory).filter(
                DocumentHistory.document_id == document_id
            ).order_by(desc(DocumentHistory.create_dt), desc(DocumentHistory.document_history_id)).first()

        if not version:
            return None

        return DocumentService.build_export_json(db, version)

    @staticmethod
    def archive_document(db: Session, document_id: str, company_id: str, user_id: str) -> bool:
        """Archive a document (soft delete)."""
        document = db.query(Document).filter(
            Document.document_id == document_id,
            Document.company_id == company_id
        ).first()
        if not document:
            return False
        try:
            document.status = "archived"
            document.update_by = user_id
            document.update_dt = utcnow()
            db.commit()
            log_audit(
                db,
                user_id=user_id,
                action_type="DOCUMENT_DELETE",
                entity_type="document",
                log_type="success",
                entity_id=document.document_id,
                details={"document_name": document.document_name},
                ip_address=None,
            )

            logger.info(f"Document archived: {document_id}")
            return True
        except Exception as e:
            db.rollback()
            log_audit(
                db,
                user_id=user_id,
                action_type="DOCUMENT_DELETE",
                entity_type="document",
                log_type="error",
                entity_id=document.document_id,
                details={"document_name": document.document_name, "error": str(e)},
                ip_address=None,
            )
            return False
