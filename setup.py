#!/usr/bin/env python3
"""
Ultra-optimized database and cache seeder.
Populates MongoDB and synchronizes the Redis Geo-Index.
"""
import asyncio
import random
import os
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
from app.models.mongo_models import User, Cab, RidePool, RideRequest
import redis.asyncio as redis

MONGODB_URL = "mongodb://127.0.0.1:27017"
REDIS_URL = "redis://127.0.0.1:6379"
DATABASE_NAME = "ride_pooling"
REDIS_GEO_KEY = "active_pools_geo"

async def setup_database():
    """Initialize MongoDB and Redis with sample data"""
    # 1. Setup Clients
    client = AsyncIOMotorClient(MONGODB_URL)
    await init_beanie(
        database=client[DATABASE_NAME],
        document_models=[User, Cab, RidePool, RideRequest]
    )
    
    r_client = redis.from_url(REDIS_URL, decode_responses=True)
    
    print("Cleaning up existing data...")
    await User.delete_all()
    await Cab.delete_all()
    await RidePool.delete_all()
    await RideRequest.delete_all()
    await r_client.delete(REDIS_GEO_KEY)
    
    print("Creating 100 users...")
    users = [
        User(name=f"User {i}", email=f"user{i}@example.com") 
        for i in range(100)
    ]
    await User.insert_many(users)
    
    print("Creating 50 cabs near NYC...")
    cabs = []
    # Centering around the coordinates used in test.py: 40.7128, -74.0060
    base_lat = 40.7128
    base_lng = -74.0060
    
    for i in range(50):
        # Create a cluster of cabs within 2-3km of the test request
        lat = base_lat + random.uniform(-0.01, 0.01)
        lng = base_lng + random.uniform(-0.01, 0.01)
        cab = Cab(
            license_plate=f"NYC-{i:04d}",
            location={"type": "Point", "coordinates": [lng, lat]},
            is_active=True
        )
        await cab.insert()
        cabs.append(cab)
    
    print("Creating 1,000 active ride pools and syncing Redis...")
    pool_objects = []
    redis_pipeline = r_client.pipeline()
    
    for i in range(1000):
        cab = random.choice(cabs)
        lng, lat = cab.location["coordinates"]
        
        # Add slight jitter to pool locations within search radius
        p_lat = lat + random.uniform(-0.002, 0.002)
        p_lng = lng + random.uniform(-0.002, 0.002)
        
        pool = RidePool(
            cab_id=str(cab.id),
            remaining_seats=random.randint(2, 4),
            remaining_luggage_capacity=random.randint(2, 5),
            location={"type": "Point", "coordinates": [p_lng, p_lat]},
            status="matching",
            total_deviation_km=0.0
        )
        pool_objects.append(pool)

    # Batch insert to MongoDB
    await RidePool.insert_many(pool_objects)
    
    # Sync to Redis Georadius
    for p in pool_objects:
        lng, lat = p.location["coordinates"]
        redis_pipeline.geoadd(REDIS_GEO_KEY, (lng, lat, str(p.id)))
    
    await redis_pipeline.execute()
    
    print(f"✅ Setup complete!")
    print(f"   MongoDB: {len(pool_objects)} pools created.")
    print(f"   Redis:   Geo-index '{REDIS_GEO_KEY}' populated.")
    
    # Motor's close() is synchronous
    client.close()
    # Use aclose() to avoid DeprecationWarning
    await r_client.aclose()

if __name__ == "__main__":
    asyncio.run(setup_database())