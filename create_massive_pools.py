#!/usr/bin/env python3
"""Create massive number of pools"""
import asyncio
import random
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
from app.models.mongo_models import Cab, RidePool

async def create():
    client = AsyncIOMotorClient("mongodb://localhost:27017")
    await init_beanie(
        database=client["ride_pooling"],
        document_models=[Cab, RidePool]
    )
    
    await RidePool.delete_all()
    
    print("Creating 20,000 pools...")
    
    cabs = await Cab.find_all().to_list()
    
    pools_created = 0
    for cab in cabs:
        for i in range(400):  # 400 pools per cab = 20,000 total
            pool = RidePool(
                cab_id=str(cab.id),
                current_route=[],
                total_deviation_km=0.0,
                remaining_seats=random.randint(2, 4),
                remaining_luggage_capacity=random.randint(1, 3),
                status="matching"
            )
            await pool.insert()
            pools_created += 1
            
            if pools_created % 1000 == 0:
                print(f"Created {pools_created} pools...")
    
    print(f"Done! Created {pools_created} pools")
    client.close()

if __name__ == "__main__":
    asyncio.run(create())
