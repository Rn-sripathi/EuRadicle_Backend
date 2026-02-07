"""User form Pydantic models."""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


class UserFormCreate(BaseModel):
    """Request model for user form submission."""
    first_name: str = Field(..., min_length=1, max_length=100, description="User's first name")
    last_name: str = Field(..., min_length=1, max_length=100, description="User's last name")
    email: EmailStr = Field(..., description="User's email address")
    phone: Optional[str] = Field(None, max_length=20, description="User's phone number")
    
    class Config:
        json_schema_extra = {
            "example": {
                "first_name": "John",
                "last_name": "Doe",
                "email": "john.doe@example.com",
                "phone": "+1234567890"
            }
        }


class UserFormResponse(BaseModel):
    """Response model for user form submission."""
    id: str = Field(..., description="Unique user ID")
    first_name: str
    last_name: str
    email: EmailStr
    phone: Optional[str] = None
    created_at: datetime
    message: str = "Form submitted successfully"


class UserFormInDB(BaseModel):
    """Database model for user form data."""
    first_name: str
    last_name: str
    email: str
    phone: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
