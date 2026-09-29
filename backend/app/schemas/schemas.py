from pydantic import BaseModel, EmailStr, Field, field_validator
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
    refresh_expires_in: int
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


# ===== Document Validation Schemas =====

class QualityRow(BaseModel):
    id: str
    pcaName: str = ""
    pcaUri: str = ""
    symbol: str = ""
    uom: str = ""
    uomLabel: str = ""
    uomSymbol: str = ""
    internalName: str = ""
    internalUri: str = ""
    internalUnit: str = ""
    dataType: str = ""
    status: str = ""


class ActivityRow(BaseModel):
    id: str
    pcaName: str = ""
    pcaUri: str = ""
    internalName: str = ""
    internalUri: str = ""
    returnType: str = ""
    status: str = ""


class SectionData(BaseModel):
    id: str
    pcaClass: Optional[Dict[str, Any]] = None
    qualities: List[QualityRow] = Field(default_factory=list)
    activities: List[ActivityRow] = Field(default_factory=list)

    @field_validator("pcaClass", mode="before")
    @classmethod
    def normalise_pca_class(cls, value):
        """Accept the editor and validation-pipeline PCA class shapes."""
        if value is None:
            return None
        if isinstance(value, str):
            value = {"pcaUri": value}
        if not isinstance(value, dict):
            return value
        normalised = dict(value)
        if not normalised.get("pcaUri") and normalised.get("classUri"):
            normalised["pcaUri"] = normalised["classUri"]
        if not normalised.get("pcaName") and normalised.get("classLabel"):
            normalised["pcaName"] = normalised["classLabel"]
        return normalised


class ValidateAllRequest(BaseModel):
    document_id: Optional[str] = None
    sections: List[SectionData] = Field(default_factory=list)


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


