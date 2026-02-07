"""Certificate download router."""
from fastapi import APIRouter, HTTPException, status, Query
from fastapi.responses import Response
from app.database import get_database
from app.middleware.rate_limit import limiter
from fastapi import Request

router = APIRouter(prefix="/api/certificates", tags=["Certificates"])


@router.get(
    "/{certificate_no}",
    summary="Download certificate",
    description="Download a certificate by its certificate number. User must provide their name for verification."
)
@limiter.limit("20/minute")
async def download_certificate(
    request: Request,
    certificate_no: str,
    first_name: str = Query(..., min_length=1, max_length=100, description="Your first name"),
    last_name: str = Query(..., min_length=1, max_length=100, description="Your last name")
):
    """
    Download certificate by certificate number.
    
    - **certificate_no**: The unique certificate number (in URL path)
    - **first_name**: Your first name (query parameter)
    - **last_name**: Your last name (query parameter)
    
    Returns the certificate file as a downloadable attachment.
    """
    db = get_database()
    
    # Find certificate by number
    certificate = await db.certificates.find_one({
        "certificate_no": certificate_no.strip().upper()
    })
    
    if not certificate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Certificate not found. Please check the certificate number."
        )
    
    # Verify recipient name (case-insensitive comparison)
    # First try matching individual first_name and last_name fields
    cert_first_name = certificate.get("first_name", "").lower().strip()
    cert_last_name = certificate.get("last_name", "").lower().strip()
    provided_first = first_name.strip().lower()
    provided_last = last_name.strip().lower()
    
    # Match against individual fields if they exist, otherwise fall back to combined recipient_name
    if cert_first_name and cert_last_name:
        name_match = (cert_first_name == provided_first and cert_last_name == provided_last)
    else:
        # Fallback for old certificates that only have recipient_name
        recipient_name = certificate.get("recipient_name", "").lower()
        provided_name = f"{provided_first} {provided_last}"
        name_match = (recipient_name == provided_name)
    
    # Check if the provided name matches the recipient
    if not name_match:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Name does not match the certificate recipient. Please verify your details."
        )
    
    # Get file data
    file_data = certificate.get("file_data")
    file_name = certificate.get("file_name", f"{certificate_no}.pdf")
    file_type = certificate.get("file_type", "application/pdf")
    
    if not file_data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Certificate file is missing. Please contact support."
        )
    
    # Return file as downloadable response
    return Response(
        content=file_data,
        media_type=file_type,
        headers={
            "Content-Disposition": f'attachment; filename="{file_name}"',
            "Content-Length": str(len(file_data))
        }
    )


@router.get(
    "/{certificate_no}/verify",
    summary="Verify certificate exists",
    description="Check if a certificate exists without downloading it."
)
@limiter.limit("30/minute")
async def verify_certificate(request: Request, certificate_no: str):
    """
    Verify if a certificate exists by its number.
    Returns basic certificate information without the file.
    """
    db = get_database()
    
    certificate = await db.certificates.find_one(
        {"certificate_no": certificate_no.strip().upper()},
        {"file_data": 0}  # Exclude file data from query
    )
    
    if not certificate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Certificate not found"
        )
    
    return {
        "exists": True,
        "certificate_no": certificate["certificate_no"],
        "recipient_name": certificate["recipient_name"],
        "description": certificate.get("description"),
        "created_at": certificate["created_at"]
    }
