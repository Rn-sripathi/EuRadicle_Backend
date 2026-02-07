"""Admin authentication and certificate management router."""
from fastapi import APIRouter, HTTPException, status, Depends, UploadFile, File, Form, Request
from datetime import datetime
from bson import ObjectId
from typing import Optional
from app.database import get_database
from app.models.admin import (
    AdminSignup, AdminLogin, AdminResponse, TokenResponse
)
from app.models.certificate import CertificateResponse, CertificateListResponse
from app.services.auth import (
    hash_password, verify_password, create_access_token,
    get_current_admin, blacklist_token, verify_admin_secret,
    decode_access_token
)
from app.config import get_settings
from app.middleware.rate_limit import limiter
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

settings = get_settings()
security = HTTPBearer()

router = APIRouter(prefix="/api/admin", tags=["Admin"])

# Allowed file types for certificates
ALLOWED_FILE_TYPES = {
    "application/pdf": ".pdf",
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg"
}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


@router.post(
    "/signup",
    response_model=AdminResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Admin registration",
    description="Register a new admin account. Requires the admin secret key."
)
@limiter.limit("5/hour")
async def admin_signup(request: Request, admin_data: AdminSignup):
    """
    Create a new admin account with the following requirements:
    - **username**: 3-50 characters, alphanumeric and underscores only
    - **email**: Valid email address (must be unique)
    - **password**: Min 8 chars with uppercase, lowercase, digit, and special char
    - **secret_key**: Must match the ADMIN_SECRET_KEY environment variable
    """
    # Verify secret key
    if not verify_admin_secret(admin_data.secret_key):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid admin secret key"
        )
    
    db = get_database()
    
    # Check if email already exists
    existing_email = await db.admins.find_one({"email": admin_data.email.lower()})
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An admin with this email already exists"
        )
    
    # Check if username already exists
    existing_username = await db.admins.find_one({"username": admin_data.username.lower()})
    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This username is already taken"
        )
    
    # Hash password and create admin document
    admin_doc = {
        "username": admin_data.username.lower(),
        "email": admin_data.email.lower(),
        "hashed_password": hash_password(admin_data.password),
        "created_at": datetime.utcnow(),
        "last_login": None,
        "is_active": True
    }
    
    result = await db.admins.insert_one(admin_doc)
    
    return AdminResponse(
        id=str(result.inserted_id),
        username=admin_doc["username"],
        email=admin_doc["email"],
        created_at=admin_doc["created_at"],
        last_login=None
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Admin login",
    description="Authenticate admin and receive JWT access token."
)
@limiter.limit("10/minute")
async def admin_login(request: Request, login_data: AdminLogin):
    """
    Authenticate with email and password to receive a JWT token.
    Token expires after the configured time (default: 1 hour).
    """
    db = get_database()
    
    # Find admin by email
    admin = await db.admins.find_one({
        "email": login_data.email.lower(),
        "is_active": True
    })
    
    if not admin:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Verify password
    if not verify_password(login_data.password, admin["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Update last login
    await db.admins.update_one(
        {"_id": admin["_id"]},
        {"$set": {"last_login": datetime.utcnow()}}
    )
    
    # Create access token
    access_token = create_access_token(
        data={
            "admin_id": str(admin["_id"]),
            "email": admin["email"],
            "username": admin["username"]
        }
    )
    
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.access_token_expire_minutes * 60
    )


@router.post(
    "/logout",
    status_code=status.HTTP_200_OK,
    summary="Admin logout",
    description="Invalidate the current JWT token."
)
async def admin_logout(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    current_admin: dict = Depends(get_current_admin)
):
    """
    Logout and invalidate the current access token.
    The token will be blacklisted and cannot be used again.
    """
    token = credentials.credentials
    
    # Decode to get expiration time
    payload = decode_access_token(token)
    if payload and "exp" in payload:
        expires_at = datetime.fromtimestamp(payload["exp"])
    else:
        expires_at = datetime.utcnow()
    
    # Blacklist the token
    await blacklist_token(token, expires_at)
    
    return {"message": "Successfully logged out"}


@router.get(
    "/me",
    response_model=AdminResponse,
    summary="Get current admin",
    description="Get the currently authenticated admin's information."
)
async def get_current_admin_info(current_admin: dict = Depends(get_current_admin)):
    """Get current admin's profile information."""
    db = get_database()
    
    admin = await db.admins.find_one({"_id": ObjectId(current_admin["admin_id"])})
    
    if not admin:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Admin not found"
        )
    
    return AdminResponse(
        id=str(admin["_id"]),
        username=admin["username"],
        email=admin["email"],
        created_at=admin["created_at"],
        last_login=admin.get("last_login")
    )


@router.post(
    "/certificates",
    response_model=CertificateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload certificate",
    description="Upload a new certificate (admin only)."
)
async def upload_certificate(
    certificate_no: str = Form(..., min_length=1, max_length=100),
    first_name: str = Form(..., min_length=1, max_length=100),
    last_name: str = Form(..., min_length=1, max_length=100),
    description: Optional[str] = Form(None, max_length=500),
    file: UploadFile = File(...),
    current_admin: dict = Depends(get_current_admin)
):
    """
    Upload a certificate file with metadata.
    
    - **certificate_no**: Unique certificate number
    - **first_name**: First name of the certificate recipient
    - **last_name**: Last name of the certificate recipient
    - **description**: Optional description
    - **file**: Certificate file (PDF, PNG, or JPG, max 10MB)
    """
    # Validate file type
    if file.content_type not in ALLOWED_FILE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file type. Allowed: {', '.join(ALLOWED_FILE_TYPES.values())}"
        )
    
    # Read file content
    file_content = await file.read()
    
    # Validate file size
    if len(file_content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Maximum size: {MAX_FILE_SIZE // (1024 * 1024)}MB"
        )
    
    db = get_database()
    
    # Check if certificate number already exists
    existing = await db.certificates.find_one({"certificate_no": certificate_no.strip().upper()})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A certificate with this number already exists"
        )
    
    # Create certificate document
    cert_doc = {
        "certificate_no": certificate_no.strip().upper(),
        "first_name": first_name.strip(),
        "last_name": last_name.strip(),
        "recipient_name": f"{first_name.strip()} {last_name.strip()}",
        "description": description.strip() if description else None,
        "file_name": file.filename or f"{certificate_no}{ALLOWED_FILE_TYPES[file.content_type]}",
        "file_type": file.content_type,
        "file_data": file_content,
        "created_at": datetime.utcnow(),
        "uploaded_by": current_admin["admin_id"]
    }
    
    result = await db.certificates.insert_one(cert_doc)
    
    return CertificateResponse(
        id=str(result.inserted_id),
        certificate_no=cert_doc["certificate_no"],
        recipient_name=cert_doc["recipient_name"],
        description=cert_doc["description"],
        file_name=cert_doc["file_name"],
        file_type=cert_doc["file_type"],
        created_at=cert_doc["created_at"],
        uploaded_by=cert_doc["uploaded_by"]
    )


@router.get(
    "/certificates",
    response_model=CertificateListResponse,
    summary="List all certificates",
    description="Get a list of all uploaded certificates (admin only)."
)
async def list_certificates(
    skip: int = 0,
    limit: int = 50,
    current_admin: dict = Depends(get_current_admin)
):
    """Get all certificates with pagination."""
    db = get_database()
    
    certificates = []
    cursor = db.certificates.find(
        {},
        {"file_data": 0}  # Exclude binary data
    ).skip(skip).limit(limit).sort("created_at", -1)
    
    async for cert in cursor:
        certificates.append(CertificateResponse(
            id=str(cert["_id"]),
            certificate_no=cert["certificate_no"],
            recipient_name=cert["recipient_name"],
            description=cert.get("description"),
            file_name=cert["file_name"],
            file_type=cert["file_type"],
            created_at=cert["created_at"],
            uploaded_by=cert["uploaded_by"]
        ))
    
    total = await db.certificates.count_documents({})
    
    return CertificateListResponse(certificates=certificates, total=total)


@router.delete(
    "/certificates/{certificate_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete certificate",
    description="Delete a certificate by ID (admin only)."
)
async def delete_certificate(
    certificate_id: str,
    current_admin: dict = Depends(get_current_admin)
):
    """Delete a certificate by its MongoDB ID."""
    db = get_database()
    
    try:
        obj_id = ObjectId(certificate_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid certificate ID format"
        )
    
    result = await db.certificates.delete_one({"_id": obj_id})
    
    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Certificate not found"
        )
    
    return {"message": "Certificate deleted successfully"}
