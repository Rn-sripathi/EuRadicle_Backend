"""Certificate Pydantic models."""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class CertificateCreate(BaseModel):
    """Request model for certificate upload (admin only)."""
    certificate_no: str = Field(..., min_length=1, max_length=100, description="Unique certificate number")
    recipient_name: str = Field(..., min_length=1, max_length=200, description="Name of certificate recipient")
    description: Optional[str] = Field(None, max_length=500, description="Certificate description")
    
    class Config:
        json_schema_extra = {
            "example": {
                "certificate_no": "CERT-2024-001",
                "recipient_name": "John Doe",
                "description": "Certificate of Completion - Web Development Course"
            }
        }


class CertificateResponse(BaseModel):
    """Response model for certificate data."""
    id: str
    certificate_no: str
    recipient_name: str
    description: Optional[str] = None
    file_name: str
    file_type: str
    created_at: datetime
    uploaded_by: str


class CertificateListResponse(BaseModel):
    """Response model for certificate list."""
    certificates: list[CertificateResponse]
    total: int


class CertificateInDB(BaseModel):
    """Database model for certificate."""
    certificate_no: str
    recipient_name: str
    description: Optional[str] = None
    file_name: str
    file_type: str
    file_data: bytes  # Binary file data
    created_at: datetime = Field(default_factory=datetime.utcnow)
    uploaded_by: str  # Admin ID who uploaded


class CertificateDownloadRequest(BaseModel):
    """Request model for certificate download verification."""
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    certificate_no: str = Field(..., min_length=1, max_length=100)
