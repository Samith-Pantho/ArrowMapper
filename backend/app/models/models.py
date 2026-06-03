from sqlalchemy import Column, String, Integer, JSON, DateTime, ForeignKey, UniqueConstraint, Index, Float, Text
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.models.base import BaseModel


# ===== Authentication & Company Tables =====

class Company(BaseModel):
    """Company entity."""
    __tablename__ = "company"

    company_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    company_name = Column(String(255), nullable=False, index=True)
    contact_email = Column(String(255), nullable=True)
    contact_phone = Column(String(20), nullable=True)
    status = Column(String(50), default="active")

    # Relationships
    users = relationship("User", back_populates="company", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="company", cascade="all, delete-orphan")
    company_mapping_quality = relationship("CompanyMappingQuality", back_populates="company", cascade="all, delete-orphan")
    company_mapping_potential = relationship("CompanyMappingPotential", back_populates="company", cascade="all, delete-orphan")


class User(BaseModel):
    """User entity."""
    __tablename__ = "user"

    user_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    company_id = Column(String(36), ForeignKey("company.company_id"), nullable=False)
    email = Column(String(255), nullable=False, unique=True, index=True)
    full_name = Column(String(255), nullable=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), default="user")  # admin, manager, user
    status = Column(String(50), default="active")
    last_login = Column(DateTime, nullable=True)

    # Relationships
    company = relationship("Company", back_populates="users")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")


class AuditLog(BaseModel):
    """Audit log for tracking user actions."""
    __tablename__ = "audit_log"

    audit_log_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("user.user_id"), nullable=True)
    action_type = Column(String(50), nullable=False, index=True)  # LOGIN, CREATE, UPDATE, DELETE
    entity_type = Column(String(50), nullable=False)  # document, mapping, version
    entity_id = Column(String(36), nullable=True, index=True)
    ip_address = Column(String(45), nullable=True)
    details = Column(Text, nullable=True)
    log_type = Column(String(10), nullable=True, default="info", index=True)  # success, error, info
    create_dt = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Relationships
    user = relationship("User", back_populates="audit_logs")


class SystemConfig(BaseModel):
    """Key-value store for application-level configuration (e.g., cached ontology version)."""
    __tablename__ = "system_config"

    config_key = Column(String(100), primary_key=True)
    config_value = Column(Text, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class OntologyFile(BaseModel):
    """Stores metadata for generated ontology (.ttl) files."""
    __tablename__ = "ontology_file"

    file_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(1024), nullable=False)
    created_by = Column(String(36), ForeignKey("user.user_id"), nullable=True)
    created_by_name = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    creator = relationship("User", foreign_keys=[created_by])


# ===== Document & Versioning Tables =====

class Document(BaseModel):
    """Document entity."""
    __tablename__ = "document"

    document_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    company_id = Column(String(36), ForeignKey("company.company_id"), nullable=False, index=True)
    document_name = Column(String(255), nullable=False)
    document_version_latest = Column(String(10), default="1.0")
    status = Column(String(50), default="active")  # active, archived
    create_dt = Column(DateTime, default=datetime.utcnow, nullable=False)
    create_by = Column(String(36), ForeignKey("user.user_id"), nullable=False)
    update_dt = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    update_by = Column(String(36), ForeignKey("user.user_id"), nullable=True)

    # Relationships
    company = relationship("Company", back_populates="documents", foreign_keys=[company_id])
    history = relationship("DocumentHistory", back_populates="document", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("company_id", "document_name", name="uk_company_document_name"),
        Index("idx_company_document", "company_id", "status"),
    )


class DocumentHistory(BaseModel):
    """Document version history - immutable records."""
    __tablename__ = "document_history"

    document_history_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    document_id = Column(String(36), ForeignKey("document.document_id"), nullable=False, index=True)
    company_id = Column(String(36), ForeignKey("company.company_id"), nullable=False)
    document_version = Column(String(10), nullable=False)
    previous_history_id = Column(String(36), ForeignKey("document_history.document_history_id"), nullable=True)
    content_json = Column(JSON, nullable=False)  # Full internal JSON
    ontology_version = Column(String(50), nullable=True)
    create_by = Column(String(36), ForeignKey("user.user_id"), nullable=False)
    create_dt = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Relationships
    document = relationship("Document", back_populates="history", foreign_keys=[document_id])
    pca_rdl_ontologies = relationship("PCArdlOntology", back_populates="document_history")

    __table_args__ = (
        UniqueConstraint("document_id", "document_version", name="uk_document_version"),
        Index("idx_document_history_document_version", "document_id", "document_version"),
    )


# ===== Ontology Selection Tables =====

class PCArdlOntology(BaseModel):
    """PCA RDL ontology class registry — one row per class per document version."""
    __tablename__ = "pca_rdl_ontology"

    pca_rdl_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    document_history_id = Column(String(36), ForeignKey("document_history.document_history_id"), nullable=True, index=True)
    pca_rdl_class = Column(String(255), nullable=False)
    pca_rdl_class_uri = Column(String(500), nullable=False, index=True)
    pca_rdl_ontology_version = Column(String(50), nullable=False)
    create_by = Column(String(36), ForeignKey("user.user_id"), nullable=False)
    create_dt = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    document_history = relationship("DocumentHistory", back_populates="pca_rdl_ontologies")
    qualities = relationship("PCArdlQuality", back_populates="pca_rdl_ontology", cascade="all, delete-orphan")
    potentials = relationship("PCArdlPotential", back_populates="pca_rdl_ontology", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("pca_rdl_class_uri", "document_history_id", name="uk_pca_rdl_ontology_class_version"),
        Index("idx_pca_rdl_ontology_history", "document_history_id"),
    )


# ===== Property Definition Tables =====

class PCArdlQuality(BaseModel):
    """PCA RDL Quality property definitions."""
    __tablename__ = "pca_rdl_quality"

    pca_rdl_quality_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    pca_rdl_id = Column(String(36), ForeignKey("pca_rdl_ontology.pca_rdl_id"), nullable=False)
    pca_rdl_quality_name = Column(String(255), nullable=False)
    pca_rdl_quality_uri = Column(String(500), nullable=True)
    pca_rdl_quality_data_type = Column(String(100), nullable=True)
    pca_rdl_quality_unit_type = Column(String(50), nullable=True)
    create_by = Column(String(36), ForeignKey("user.user_id"), nullable=False)
    create_dt = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    pca_rdl_ontology = relationship("PCArdlOntology", back_populates="qualities")
    company_mappings = relationship("CompanyMappingQuality", back_populates="pca_rdl_quality", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("pca_rdl_id", "pca_rdl_quality_uri", name="uk_pca_rdl_quality_uri"),
        Index("idx_pca_rdl_quality_uri", "pca_rdl_quality_uri"),
    )


class PCArdlPotential(BaseModel):
    """PCA RDL Potential property definitions."""
    __tablename__ = "pca_rdl_potential"

    pca_rdl_potential_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    pca_rdl_id = Column(String(36), ForeignKey("pca_rdl_ontology.pca_rdl_id"), nullable=False)
    pca_rdl_potential_name = Column(String(255), nullable=False)
    pca_rdl_potential_uri = Column(String(500), nullable=True)
    pca_rdl_potential_return_type = Column(String(100), nullable=True)
    create_by = Column(String(36), ForeignKey("user.user_id"), nullable=False)
    create_dt = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    pca_rdl_ontology = relationship("PCArdlOntology", back_populates="potentials")
    company_mappings = relationship("CompanyMappingPotential", back_populates="pca_rdl_potential", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("pca_rdl_id", "pca_rdl_potential_uri", name="uk_pca_rdl_potential_uri"),
        Index("idx_pca_rdl_potential_uri", "pca_rdl_potential_uri"),
    )


# ===== Company Mapping Tables =====

class CompanyMappingQuality(BaseModel):
    """Company-specific Quality property mappings."""
    __tablename__ = "company_mapping_quality"

    company_mapping_quality_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    pca_rdl_quality_id = Column(String(36), ForeignKey("pca_rdl_quality.pca_rdl_quality_id"), nullable=False)
    company_id = Column(String(36), ForeignKey("company.company_id"), nullable=False)
    company_mapping_quality_name = Column(String(255), nullable=False)
    company_mapping_quality_uri = Column(String(500), nullable=True)
    company_mapping_quality_data_type = Column(String(100), nullable=True)
    company_mapping_quality_unit_type = Column(String(50), nullable=True)
    confidence_score = Column(Float, default=1.0)
    validation_status = Column(String(50), default="valid")
    corrections_log = Column(JSON, nullable=True)
    create_by = Column(String(36), ForeignKey("user.user_id"), nullable=False)
    create_dt = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    company = relationship("Company", back_populates="company_mapping_quality")
    pca_rdl_quality = relationship("PCArdlQuality", back_populates="company_mappings")

    __table_args__ = (
        Index("idx_company_mapping_quality", "company_id", "pca_rdl_quality_id"),
    )


class CompanyMappingPotential(BaseModel):
    """Company-specific Potential property mappings."""
    __tablename__ = "company_mapping_potential"

    company_mapping_potential_id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    pca_rdl_potential_id = Column(String(36), ForeignKey("pca_rdl_potential.pca_rdl_potential_id"), nullable=False)
    company_id = Column(String(36), ForeignKey("company.company_id"), nullable=False)
    company_mapping_potential_name = Column(String(255), nullable=False)
    company_mapping_potential_uri = Column(String(500), nullable=True)
    company_mapping_potential_return_type = Column(String(100), nullable=True)
    confidence_score = Column(Float, default=1.0)
    validation_status = Column(String(50), default="valid")
    corrections_log = Column(JSON, nullable=True)
    create_by = Column(String(36), ForeignKey("user.user_id"), nullable=False)
    create_dt = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    company = relationship("Company", back_populates="company_mapping_potential")
    pca_rdl_potential = relationship("PCArdlPotential", back_populates="company_mappings")

    __table_args__ = (
        Index("idx_company_mapping_potential", "company_id", "pca_rdl_potential_id"),
    )
