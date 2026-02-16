#!/usr/bin/env python3
"""
Initialize MongoDB with sample data for ride pooling system
"""
import asyncio
import random
from datetime import datetime
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
from app.models.mongo_models import User, Cab, RidePool, RideRequest

MONGODB_URL = "mongodb://localhost:27017"
DATABASE_NAME = "ride_pooling"

async def init_database():
    """Initialize MongoDB with sample data"""
    
    print("Connecting to MongoDB...")
    client = AsyncIOMotorClient(MONGODB_URL)
    
    # Initialize Beanie
    await init_beanie(
        database=client[DATABASE_NAME],
        document_models=[User, Cab, RidePool, RideRequest]
    )
    
    print("MongoDB connected successfully")
    
    # Clear existing data
    print("Clearing existing data...")
    await User.delete_all()
    await Cab.delete_all()
    await RidePool.delete_all()
    await RideRequest.delete_all()
    
    # Create sample users
    print("Creating sample users...")
    users = []
    for i in range(1, 101):
        user = User(
            name=f"User {i}",
            email=f"user{i}@example.com",
            default_detour_tolerance=random.uniform(10, 30)
        )
        await user.insert()
        users.append(user)
    
    print(f"Created {len(users)} users")
    
    # Create sample cabs
    print("Creating sample cabs...")
    cabs = []
    
    # NYC area coordinates (JFK and LGA airports)
    airport_locations = [
        (40.6413, -73.7781),  # JFK
        (40.7769, -73.8740),  # LGA
    ]
    
    for i in range(1, 51):
        base_location = random.choice(airport_locations)
        lat = base_location[0] + random.uniform(-0.05, 0.05)
        lng = base_location[1] + random.uniform(-0.05, 0.05)
        
        cab = Cab(
            license_plate=f"NYC-{i:04d}",
            max_seats=4,
            max_luggage=3,
            location={
                "type": "Point",
                "coordinates": [lng, lat]  # GeoJSON format: [longitude, latitude]
            },
            is_active=True
        )
        await cab.insert()
        cabs.append(cab)
    
    print(f"Created {len(cabs)} cabs")
    
    # Create sample ride pools
    print("Creating sample ride pools...")
    pools = []
    
    for cab in cabs[:30]:  # Create pools for first 30 cabs
        pool = RidePool(
            cab_id=str(cab.id),
            current_route=[],
            total_deviation_km=0.0,
            remaining_seats=random.randint(1, 4),
            remaining_luggage_capacity=random.randint(0, 3),
            status="matching"
        )
        await pool.insert()
        pools.append(pool)
    
    print(f"Created {len(pools)} ride pools")
    
    # Verify indexes
    print("\nVerifying indexes...")
    db = client[DATABASE_NAME]
    
    for collection_name in ["users", "cabs", "ride_pools", "ride_requests"]:
        indexes = await db[collection_name].index_information()
        print(f"{collection_name}: {len(indexes)} indexes")
        for idx_name, idx_info in indexes.items():
            if idx_name != "_id_":
                print(f"  - {idx_name}: {idx_info.get('key', [])}")
    
    print("\nDatabase initialization complete!")
    print(f"MongoDB URL: {MONGODB_URL}")
    print(f"Database: {DATABASE_NAME}")
    print(f"Users: {len(users)}")
    print(f"Cabs: {len(cabs)}")
    print(f"Active Pools: {len(pools)}")
    
    client.close()

if __name__ == "__main__":
    asyncio.run(init_database())
