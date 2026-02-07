"""Admin authentication Pydantic models."""
from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional
from datetime import datetime
import re


class AdminSignup(BaseModel):
    """Request model for admin registration."""
    username: str = Field(..., min_length=3, max_length=50, description="Admin username")
    email: EmailStr = Field(..., description="Admin email address")
    password: str = Field(..., min_length=8, max_length=100, description="Admin password")
    secret_key: str = Field(..., description="Secret key for admin registration")
    
    @field_validator('password')
    @classmethod
    def validate_password(cls, v: str) -> str:
        """Validate password strength."""
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not re.search(r'\d', v):
            raise ValueError('Password must contain at least one digit')
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', v):
            raise ValueError('Password must contain at least one special character')
        return v
    
    @field_validator('username')
    @classmethod
    def validate_username(cls, v: str) -> str:
        """Validate username format."""
        if not re.match(r'^[a-zA-Z0-9_]+$', v):
            raise ValueError('Username can only contain letters, numbers, and underscores')
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "username": "admin_user",
                "email": "admin@example.com",
                "password": "SecurePass123!",
                "secret_key": "your-admin-secret-key"
            }
        }


class AdminLogin(BaseModel):
    """Request model for admin login."""
    email: EmailStr = Field(..., description="Admin email address")
    password: str = Field(..., description="Admin password")
    
    class Config:
        json_schema_extra = {
            "example": {
                "email": "admin@example.com",
                "password": "SecurePass123!"
            }
        }


class AdminResponse(BaseModel):
    """Response model for admin data (excludes sensitive info)."""
    id: str
    username: str
    email: EmailStr
    created_at: datetime
    last_login: Optional[datetime] = None


class TokenResponse(BaseModel):
    """Response model for JWT token."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


class TokenData(BaseModel):
    """Token payload data."""
    admin_id: str
    email: str
    exp: datetime


class AdminInDB(BaseModel):
    """Database model for admin."""
    username: str
    email: str
    hashed_password: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_login: Optional[datetime] = None
    is_active: bool = True
