"""User form submission router."""
from fastapi import APIRouter, HTTPException, status
from datetime import datetime
from bson import ObjectId
from app.database import get_database
from app.models.user import UserFormCreate, UserFormResponse
from app.middleware.rate_limit import limiter
from fastapi import Request

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.post(
    "",
    response_model=UserFormResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit user form",
    description="Submit user details form. Email must be unique."
)
@limiter.limit("10/minute")
async def create_user(request: Request, user_data: UserFormCreate):
    """
    Submit user form with the following fields:
    - **first_name**: User's first name (required)
    - **last_name**: User's last name (required)
    - **email**: User's email address (required, must be unique)
    - **phone**: User's phone number (optional)
    """
    db = get_database()
    
    # Check if email already exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email already exists"
        )
    
    # Prepare user document
    user_doc = {
        "first_name": user_data.first_name.strip(),
        "last_name": user_data.last_name.strip(),
        "email": user_data.email.lower().strip(),
        "phone": user_data.phone.strip() if user_data.phone else None,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }
    
    # Insert into database
    result = await db.users.insert_one(user_doc)
    
    return UserFormResponse(
        id=str(result.inserted_id),
        first_name=user_doc["first_name"],
        last_name=user_doc["last_name"],
        email=user_doc["email"],
        phone=user_doc["phone"],
        created_at=user_doc["created_at"],
        message="Form submitted successfully"
    )


@router.get(
    "",
    summary="Get all users (admin only - for future use)",
    include_in_schema=False  # Hidden from docs, for admin use
)
async def get_users():
    """Get all submitted user forms."""
    db = get_database()
    users = []
    
    async for user in db.users.find().sort("created_at", -1):
        users.append({
            "id": str(user["_id"]),
            "first_name": user["first_name"],
            "last_name": user["last_name"],
            "email": user["email"],
            "phone": user.get("phone"),
            "created_at": user["created_at"]
        })
    
    return {"users": users, "total": len(users)}
