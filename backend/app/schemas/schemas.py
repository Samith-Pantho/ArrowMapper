from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


# ===== Auth Schemas =====

class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class SignupRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    company_id: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "Bearer"
    expires_in: int
    user: "UserResponse"


class UserResponse(BaseModel):
    user_id: str
    email: str
    full_name: Optional[str]
    company_id: str
    company_name: str
    role: str


# ===== Company Schemas =====

class CompanyCreate(BaseModel):
    company_name: str
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None


class CompanyResponse(BaseModel):
    company_id: str
    company_name: str
    contact_email: Optional[str]
    contact_phone: Optional[str]


# ===== Document Schemas =====

class DocumentCreate(BaseModel):
    document_name: str


class DocumentResponse(BaseModel):
    document_id: str
    document_name: str
    current_version: Optional[str]
    last_modified: Optional[datetime]
    company_name: Optional[str]
    author_name: Optional[str]
    status: str


class DocumentListResponse(BaseModel):
    documents: List[DocumentResponse]
    total: int
    page: int
    limit: int

class PaginatedResponse(BaseModel):
    total: int
    skip: int
    limit: int
    items: List[DocumentResponse]


# ===== Ontology Schemas =====

class OntologyOption(BaseModel):
    uri: str
    label: str


class OntologySubclassesResponse(BaseModel):
    subclasses: List[OntologyOption]


class PCArdlPropertiesResponse(BaseModel):
    quality: List[Dict[str, Any]]
    potential: List[Dict[str, Any]]


# ===== Mapping Schemas =====

class QualityMapping(BaseModel):
    pca_rdl_quality_id: str
    company_mapping_quality_name: str
    company_mapping_quality_uri: Optional[str] = None
    company_mapping_quality_data_type: Optional[str] = None
    company_mapping_quality_unit: Optional[str] = None


class PotentialMapping(BaseModel):
    pca_rdl_potential_id: str
    company_mapping_potential_name: str
    company_mapping_potential_uri: Optional[str] = None
    company_mapping_potential_return_type: Optional[str] = None


class MappingsSaveRequest(BaseModel):
    quality_mappings: List[QualityMapping] = []
    potential_mappings: List[PotentialMapping] = []


class MappingsSaveResponse(BaseModel):
    saved: bool
    quality_count: int
    potential_count: int
    warnings: List[str] = []


class MappingsResponse(BaseModel):
    quality: List[QualityMapping] = []
    potential: List[PotentialMapping] = []


# ===== Validation Schemas =====n
class ValidationError(BaseModel):
    field: str
    message: str
    severity: str = "error"  # error, warning


class ValidationResult(BaseModel):
    row_id: str
    errors: List[ValidationError] = []
    warnings: List[ValidationError] = []


class InlineValidationRequest(BaseModel):
    rows: List[Dict[str, Any]]


class InlineValidationResponse(BaseModel):
    results: List[ValidationResult]


# ===== Document Version Schemas =====

class DocumentVersionMetadata(BaseModel):
    document_history_id: str
    version: str
    company_name: str
    author_name: str
    created_dt: datetime
    ontology_version: Optional[str]
    previous_history_id: Optional[str]


class DocumentVersionsResponse(BaseModel):
    versions: List[DocumentVersionMetadata]
    total: int


class DocumentVersionSaveRequest(BaseModel):
    content_json: Dict[str, Any]


class DocumentVersionSaveResponse(BaseModel):
    document_history_id: str
    version: str
    created_dt: datetime
    previous_history_id: Optional[str]


# ===== Audit Log Schemas =====

class AuditLogEntry(BaseModel):
    audit_log_id: str
    user_id: Optional[str]
    action_type: str
    entity_type: str
    entity_id: Optional[str]
    ip_address: Optional[str]
    details: Optional[Dict[str, Any]]
    create_dt: datetime


class AuditLogsResponse(BaseModel):
    logs: List[AuditLogEntry]
    total: int
    page: int


# ===== Comparison Schemas =====

class CompanyMappingComparison(BaseModel):
    company_id: str
    company_name: str
    mapped_name: str
    mapped_uri: Optional[str]
    data_type: Optional[str] = None
    unit: Optional[str] = None
    return_type: Optional[str] = None


class QualityPropertyComparison(BaseModel):
    pca_property: str
    pca_uri: str
    companies: List[CompanyMappingComparison]


class ComparisonResponse(BaseModel):
    pca_rdl_class: str
    quality_comparison: List[QualityPropertyComparison]
    potential_comparison: List[Dict[str, Any]]


# ===== Error Response =====

class ErrorResponse(BaseModel):
    error: str
    message: str
    details: Optional[Dict[str, Any]] = None


# Make sure to update the forward reference for UserResponse
UserResponse.model_rebuild()
