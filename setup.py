#!/usr/bin/env python3
"""
Database Seeder.
Populates MongoDB with initial data (Users, Cabs, RidePools).
Note: Spatial data is loaded into memory from MongoDB on app startup.
"""
import asyncio
import random
import os
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
from app.models.mongo_models import User, Cab, RidePool, RideRequest

MONGODB_URL = "mongodb://127.0.0.1:27017"
DATABASE_NAME = "ride_pooling"

async def setup_database():
    """Initialize MongoDB with sample data"""
    # 1. Setup Clients
    client = AsyncIOMotorClient(MONGODB_URL)
    await init_beanie(
        database=client[DATABASE_NAME],
        document_models=[User, Cab, RidePool, RideRequest]
    )
    
    print("Cleaning up existing data...")
    try:
        await User.delete_all()
        await Cab.delete_all()
        await RidePool.delete_all()
        await RideRequest.delete_all()
    except Exception as e:
        print(f"Cleanup warning: {e}")
    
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
    
    print("Creating 1,000 active ride pools...")
    pool_objects = []
    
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
    
    print(f"✅ Setup complete!")
    print(f"   MongoDB: {len(pool_objects)} pools created.")
    
    client.close()

if __name__ == "__main__":
    asyncio.run(setup_database())