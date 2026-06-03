import logging
from typing import List, Dict, Any, Tuple
from sqlalchemy.orm import Session

from app.models.models import (
    CompanyMappingQuality, CompanyMappingPotential,
    PCArdlQuality, PCArdlPotential,
)
from app.services.audit_service import log_audit

logger = logging.getLogger(__name__)


class MappingService:
    """Service for managing company property mappings."""

    @staticmethod
    def save_quality_mappings(
        db: Session,
        document_version_id: str,  # audit context only — not a DB column
        company_id: str,
        mappings: List[Dict[str, Any]],
        user_id: str,
        ip_address: str,
    ) -> Tuple[bool, str]:
        """Replace quality mappings for the given pca_rdl_quality_ids."""
        try:
            incoming_ids = [
                m["pca_rdl_quality_id"] for m in mappings if m.get("pca_rdl_quality_id")
            ]
            if incoming_ids:
                db.query(CompanyMappingQuality).filter(
                    CompanyMappingQuality.company_id == company_id,
                    CompanyMappingQuality.pca_rdl_quality_id.in_(incoming_ids),
                ).delete(synchronize_session=False)

            for mapping in mappings:
                pca_quality_id = mapping.get("pca_rdl_quality_id")
                if not pca_quality_id:
                    continue
                exists = db.query(PCArdlQuality.pca_rdl_quality_id).filter(
                    PCArdlQuality.pca_rdl_quality_id == pca_quality_id
                ).first()
                if not exists:
                    logger.warning("PCA quality %s not found, skipping", pca_quality_id)
                    continue
                db.add(CompanyMappingQuality(
                    company_id=company_id,
                    pca_rdl_quality_id=pca_quality_id,
                    company_mapping_quality_name=mapping.get("company_mapping_quality_name") or "",
                    company_mapping_quality_uri=mapping.get("company_mapping_quality_uri"),
                    company_mapping_quality_data_type=mapping.get("company_mapping_quality_data_type"),
                    company_mapping_quality_unit_type=mapping.get("company_mapping_quality_unit_type"),
                    confidence_score=float(mapping.get("confidence_score", 1.0)),
                    validation_status=mapping.get("validation_status", "valid"),
                    corrections_log=mapping.get("corrections"),
                    create_by=user_id,
                ))

            db.commit()
            log_audit(
                db, user_id=user_id, action_type="MAPPING_SAVE",
                entity_type="quality", log_type="success",
                entity_id=document_version_id,
                details={"count": len(mappings), "entity_type": "quality"},
                ip_address=None,
            )
            logger.info("Saved %d quality mappings for company %s", len(mappings), company_id)
            return True, "Quality mappings saved successfully"

        except Exception as e:
            db.rollback()
            log_audit(
                db, user_id=user_id, action_type="MAPPING_SAVE",
                entity_type="quality", log_type="error",
                entity_id=document_version_id,
                details={"count": len(mappings), "entity_type": "quality", "error": str(e)},
                ip_address=None,
            )
            logger.error("Error saving quality mappings: %s", e)
            return False, f"Error saving quality mappings: {e}"

    @staticmethod
    def save_potential_mappings(
        db: Session,
        document_version_id: str,  # audit context only — not a DB column
        company_id: str,
        mappings: List[Dict[str, Any]],
        user_id: str,
        ip_address: str,
    ) -> Tuple[bool, str]:
        """Replace potential mappings for the given pca_rdl_potential_ids."""
        try:
            incoming_ids = [
                m["pca_rdl_potential_id"] for m in mappings if m.get("pca_rdl_potential_id")
            ]
            if incoming_ids:
                db.query(CompanyMappingPotential).filter(
                    CompanyMappingPotential.company_id == company_id,
                    CompanyMappingPotential.pca_rdl_potential_id.in_(incoming_ids),
                ).delete(synchronize_session=False)

            for mapping in mappings:
                pca_potential_id = mapping.get("pca_rdl_potential_id")
                if not pca_potential_id:
                    continue
                exists = db.query(PCArdlPotential.pca_rdl_potential_id).filter(
                    PCArdlPotential.pca_rdl_potential_id == pca_potential_id
                ).first()
                if not exists:
                    logger.warning("PCA potential %s not found, skipping", pca_potential_id)
                    continue
                db.add(CompanyMappingPotential(
                    company_id=company_id,
                    pca_rdl_potential_id=pca_potential_id,
                    company_mapping_potential_name=mapping.get("company_mapping_potential_name") or "",
                    company_mapping_potential_uri=mapping.get("company_mapping_potential_uri"),
                    company_mapping_potential_return_type=mapping.get("company_mapping_potential_return_type"),
                    confidence_score=float(mapping.get("confidence_score", 1.0)),
                    validation_status=mapping.get("validation_status", "valid"),
                    corrections_log=mapping.get("corrections"),
                    create_by=user_id,
                ))

            db.commit()
            log_audit(
                db, user_id=user_id, action_type="MAPPING_SAVE",
                entity_type="potential", log_type="success",
                entity_id=document_version_id,
                details={"count": len(mappings), "entity_type": "potential"},
                ip_address=None,
            )
            logger.info("Saved %d potential mappings for company %s", len(mappings), company_id)
            return True, "Potential mappings saved successfully"

        except Exception as e:
            db.rollback()
            log_audit(
                db, user_id=user_id, action_type="MAPPING_SAVE",
                entity_type="potential", log_type="error",
                entity_id=document_version_id,
                details={"count": len(mappings), "entity_type": "potential", "error": str(e)},
                ip_address=None,
            )
            logger.error("Error saving potential mappings: %s", e)
            return False, f"Error saving potential mappings: {e}"

    @staticmethod
    def get_quality_mappings(
        db: Session,
        document_version_id: str,  # kept for API compat; scoped by company_id
        company_id: str,
    ) -> List[Dict[str, Any]]:
        """Retrieve all quality mappings for a company."""
        try:
            return [
                {
                    "id": m.company_mapping_quality_id,
                    "pca_rdl_quality_id": m.pca_rdl_quality_id,
                    "company_mapping_quality_name": m.company_mapping_quality_name,
                    "company_mapping_quality_uri": m.company_mapping_quality_uri,
                    "company_mapping_quality_data_type": m.company_mapping_quality_data_type,
                    "company_mapping_quality_unit_type": m.company_mapping_quality_unit_type,
                    "validation_status": m.validation_status,
                    "confidence_score": m.confidence_score,
                    "corrections": m.corrections_log or [],
                }
                for m in db.query(CompanyMappingQuality).filter(
                    CompanyMappingQuality.company_id == company_id
                ).all()
            ]
        except Exception as e:
            logger.error("Error retrieving quality mappings: %s", e)
            return []

    @staticmethod
    def get_potential_mappings(
        db: Session,
        document_version_id: str,  # kept for API compat; scoped by company_id
        company_id: str,
    ) -> List[Dict[str, Any]]:
        """Retrieve all potential mappings for a company."""
        try:
            return [
                {
                    "id": m.company_mapping_potential_id,
                    "pca_rdl_potential_id": m.pca_rdl_potential_id,
                    "company_mapping_potential_name": m.company_mapping_potential_name,
                    "company_mapping_potential_uri": m.company_mapping_potential_uri,
                    "company_mapping_potential_return_type": m.company_mapping_potential_return_type,
                    "validation_status": m.validation_status,
                    "confidence_score": m.confidence_score,
                    "corrections": m.corrections_log or [],
                }
                for m in db.query(CompanyMappingPotential).filter(
                    CompanyMappingPotential.company_id == company_id
                ).all()
            ]
        except Exception as e:
            logger.error("Error retrieving potential mappings: %s", e)
            return []

    @staticmethod
    def update_mapping_validation_status(
        db: Session,
        mapping_id: str,
        mapping_type: str,
        validation_status: str,
        confidence_score: float = None,
        user_id: str = None,
        ip_address: str = None,
    ) -> Tuple[bool, str]:
        """Update validation status of a mapping."""
        try:
            if mapping_type == "quality":
                mapping = db.query(CompanyMappingQuality).filter(
                    CompanyMappingQuality.company_mapping_quality_id == mapping_id
                ).first()
            else:
                mapping = db.query(CompanyMappingPotential).filter(
                    CompanyMappingPotential.company_mapping_potential_id == mapping_id
                ).first()

            if not mapping:
                return False, f"Mapping {mapping_id} not found"

            mapping.validation_status = validation_status
            if confidence_score is not None:
                mapping.confidence_score = confidence_score

            db.commit()

            if user_id:
                log_audit(
                    db, user_id=user_id, action_type="MAPPING_VALIDATE",
                    entity_type=mapping_type, log_type="success",
                    entity_id=mapping_id,
                    details={"entity_type": mapping_type, "validation_status": validation_status},
                    ip_address=None,
                )
            return True, "Mapping validation status updated"

        except Exception as e:
            db.rollback()
            log_audit(
                db, user_id=user_id, action_type="MAPPING_VALIDATE",
                entity_type=mapping_type, log_type="error",
                entity_id=mapping_id,
                details={"entity_type": mapping_type, "validation_status": validation_status, "error": str(e)},
                ip_address=None,
            )
            logger.error("Error updating mapping status: %s", e)
            return False, f"Error updating mapping status: {e}"
