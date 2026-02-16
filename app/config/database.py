import os
import platform
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
from app.models.mongo_models import User, Cab, RidePool, RideRequest

# MongoDB Configuration
raw_url = os.getenv("MONGODB_URL", "mongodb://127.0.0.1:27017")
# OPTIMIZATION: Force IPv4 to prevent 1-2 second DNS stall on Windows
MONGODB_URL = raw_url.replace("localhost", "127.0.0.1")
DATABASE_NAME = os.getenv("DATABASE_NAME", "ride_pooling")

mongodb_client: AsyncIOMotorClient = None

async def connect_to_mongo():
    """Initialize MongoDB with high-concurrency settings"""
    global mongodb_client
    
    # Windows-specific optimization: Reduce pool size for local dev stability
    is_windows = platform.system() == "Windows"
    max_pool = 50 if is_windows else 200
    
    mongodb_client = AsyncIOMotorClient(
        MONGODB_URL,
        maxPoolSize=max_pool,
        minPoolSize=10,
        serverSelectionTimeoutMS=2000,
        connectTimeoutMS=2000,
        socketTimeoutMS=5000,
        waitQueueTimeoutMS=2000,
        retryWrites=True,
        # Compression can add CPU overhead on low-end machines, but saves bandwidth
        compressors=['zlib']
    )
    
    await init_beanie(
        database=mongodb_client[DATABASE_NAME],
        document_models=[User, Cab, RidePool, RideRequest]
    )
    
    print(f"Connected to MongoDB: {DATABASE_NAME} (Pool: {max_pool})")

async def close_mongo_connection():
    global mongodb_client
    if mongodb_client:
        mongodb_client.close()

def get_database():
    return mongodb_client[DATABASE_NAME]