from pydantic import BaseModel, EmailStr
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


class UserResponse(BaseModel):
    user_id: str
    email: str
    full_name: Optional[str]
    company_id: str
    company_name: str
    role: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "Bearer"
    expires_in: int
    user: UserResponse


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


class PaginatedResponse(BaseModel):
    total: int
    skip: int
    limit: int
    items: List[DocumentResponse]


class DocumentVersionSaveRequest(BaseModel):
    content_json: Dict[str, Any]


# ===== Mapping Schemas =====

class QualityMapping(BaseModel):
    pca_rdl_quality_id: str
    company_mapping_quality_name: str
    company_mapping_quality_uri: Optional[str] = None
    company_mapping_quality_data_type: Optional[str] = None
    company_mapping_quality_unit_type: Optional[str] = None


class PotentialMapping(BaseModel):
    pca_rdl_potential_id: str
    company_mapping_potential_name: str
    company_mapping_potential_uri: Optional[str] = None
    company_mapping_potential_return_type: Optional[str] = None


class MappingsSaveRequest(BaseModel):
    quality_mappings: List[QualityMapping] = []
    potential_mappings: List[PotentialMapping] = []


class MappingsResponse(BaseModel):
    quality: List[QualityMapping] = []
    potential: List[PotentialMapping] = []
