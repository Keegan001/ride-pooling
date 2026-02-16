import os
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
from app.models.mongo_models import User, Cab, RidePool, RideRequest

# MongoDB Configuration
MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "ride_pooling")

# Global client instance
mongodb_client: AsyncIOMotorClient = None

async def connect_to_mongo():
    """Initialize MongoDB connection with optimized settings for 10k concurrent users"""
    global mongodb_client
    
    mongodb_client = AsyncIOMotorClient(
        MONGODB_URL,
        maxPoolSize=500,  # Increased for 10k concurrent users
        minPoolSize=50,   # Keep more connections warm
        maxIdleTimeMS=30000,  # Faster idle timeout
        serverSelectionTimeoutMS=3000,  # Faster timeout
        connectTimeoutMS=5000,
        socketTimeoutMS=30000,  # Faster socket timeout
        waitQueueTimeoutMS=5000,  # Don't wait too long for connection
        retryWrites=True,  # Auto-retry failed writes
        retryReads=True,   # Auto-retry failed reads
        w=1,  # Write concern: acknowledge from primary only (faster)
        journal=False,  # Don't wait for journal (faster, slightly less durable)
        compressors=['snappy', 'zlib'],  # Enable compression
    )
    
    # Initialize Beanie with document models
    await init_beanie(
        database=mongodb_client[DATABASE_NAME],
        document_models=[User, Cab, RidePool, RideRequest]
    )
    
    print(f"Connected to MongoDB: {DATABASE_NAME}")
    print("Optimized for 10k concurrent users with 500 connection pool")
    print("Indexes created for optimal performance")

async def close_mongo_connection():
    """Close MongoDB connection"""
    global mongodb_client
    if mongodb_client:
        mongodb_client.close()
        print("MongoDB connection closed")

def get_database():
    """Get database instance"""
    return mongodb_client[DATABASE_NAME]
