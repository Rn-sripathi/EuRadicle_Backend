"""MongoDB database connection and utilities."""
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from typing import Optional
from app.config import get_settings
import certifi

settings = get_settings()


class Database:
    """MongoDB database connection manager."""
    
    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None


db = Database()


async def connect_to_mongo():
    """Establish MongoDB connection."""
    # Use certifi for SSL certificates (required for cloud deployments)
    db.client = AsyncIOMotorClient(
        settings.mongodb_url,
        tlsCAFile=certifi.where()
    )
    db.db = db.client[settings.database_name]
    
    # Create indexes for better query performance
    await create_indexes()
    
    print(f"Connected to MongoDB: {settings.database_name}")


async def close_mongo_connection():
    """Close MongoDB connection."""
    if db.client:
        db.client.close()
        print("Closed MongoDB connection")


async def create_indexes():
    """Create database indexes for optimal performance."""
    # User collection indexes
    await db.db.users.create_index("email", unique=True)
    
    # Certificate collection indexes
    await db.db.certificates.create_index("certificate_no", unique=True)
    
    # Admin collection indexes
    await db.db.admins.create_index("email", unique=True)
    await db.db.admins.create_index("username", unique=True)
    
    # Blacklisted tokens index with TTL (auto-delete expired tokens)
    await db.db.blacklisted_tokens.create_index(
        "expires_at", 
        expireAfterSeconds=0
    )


def get_database() -> AsyncIOMotorDatabase:
    """Get database instance."""
    return db.db
