import json
import os
import asyncio
import hashlib
import random
from typing import List, Optional
from datetime import datetime, timedelta
from app.models.mongo_models import RidePool, Cab
from app.schemas.ride_request import RideRequestCreate
from app.schemas.ride_pool import RidePoolResponse
from pymongo import ReturnDocument
from bson import ObjectId
from app.core.spatial_grid import SpatialGrid
spatial_grid = SpatialGrid()

async def init_grid():
    """Load matching pools from DB into In-Memory Grid"""
    print(">>> Initializing In-Memory Spatial Grid...")
    try:
        count = 0
        async for pool in RidePool.find({"status": "matching"}):
            if pool.location and "coordinates" in pool.location:
                lon, lat = pool.location["coordinates"]
                spatial_grid.add_pool(str(pool.id), lat, lon)
                count += 1
        print(f">>> Spatial Grid Ready: Loaded {count} active pools")
    except Exception as e:
        print(f">>> Grid Init Failed: {e}")

class RideMatcher:
    def __init__(self):
        self._cab_buffer = [] # L1 Local Buffer for Cabs
        self._last_buffer_refresh = datetime.utcnow()

    async def find_best_pool(self, request: RideRequestCreate) -> Optional[RidePoolResponse]:
        """Discovery using Redis Georadius for O(1) candidate lookup"""
        # 1. In-Memory Grid Lookup (O(1), <1ms)
        try:
            nearby_ids = spatial_grid.find_nearby(
                request.pickup.latitude, 
                request.pickup.longitude, 
                radius_km=5.0
            )

            if not nearby_ids:
                return None

            # 2. Targeted DB Fetch
            pool = await RidePool.find_one({
                "_id": {"$in": [ObjectId(pid) for pid in nearby_ids[:5]]},
                "status": "matching",
                "remaining_seats": {"$gte": request.seats_required}
            })

            return self._map_to_response(pool) if pool else None
        except Exception:
            pool = await self._fallback_db_search(request)
            return self._map_to_response(pool) if pool else None

    async def _fallback_db_search(self, request: RideRequestCreate) -> Optional[RidePool]:
        """Limited geospatial fallback if Redis is empty/slow"""
        return await RidePool.find_one({
            "status": "matching",
            "remaining_seats": {"$gte": request.seats_required},
            "location": {
                "$near": {
                    "$geometry": {"type": "Point", "coordinates": [request.pickup.longitude, request.pickup.latitude]},
                    "$maxDistance": 5000
                }
            }
        })

    def _map_to_response(self, pool: RidePool) -> RidePoolResponse:
        """Helper to convert Beanie Document to Schema Response"""
        return RidePoolResponse(
            pool_id=str(pool.id), 
            cab_id=pool.cab_id,
            total_deviation_km=pool.total_deviation_km,
            route=[], 
            remaining_seats=pool.remaining_seats,
            remaining_luggage_capacity=pool.remaining_luggage_capacity
        )

    async def create_new_pool(self, request: RideRequestCreate) -> Optional[RidePoolResponse]:
        """Creates a new pool using a buffered cab list to avoid heavy DB scans"""
        try:
            cab_id = await self._get_available_cab()
            if not cab_id: return None

            new_pool = RidePool(
                cab_id=cab_id,
                remaining_seats=3,
                remaining_luggage_capacity=2,
                location={"type": "Point", "coordinates": [request.pickup.longitude, request.pickup.latitude]},
                status="matching",
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            await new_pool.insert()
            
            if spatial_grid:
                spatial_grid.add_pool(
                    str(new_pool.id), 
                    request.pickup.latitude, 
                    request.pickup.longitude
                )
            
            return self._map_to_response(new_pool)
        except Exception:
            return None

    async def _get_available_cab(self) -> Optional[str]:
        """High-performance idle cab discovery"""
        if not self._cab_buffer or (datetime.utcnow() - self._last_buffer_refresh).seconds > 10:
            cabs = await Cab.find(Cab.is_active == True).limit(20).to_list()
            self._cab_buffer = [str(c.id) for c in cabs]
            self._last_buffer_refresh = datetime.utcnow()
        
        return random.choice(self._cab_buffer) if self._cab_buffer else None

    async def book_seat_atomic(self, request: RideRequestCreate, pool: RidePoolResponse) -> bool:
        """Atomic decrement in MongoDB"""
        from app.config.database import get_database
        db = get_database()
        
        result = await db["ride_pools"].find_one_and_update(
            {"_id": ObjectId(pool.pool_id), "status": "matching", "remaining_seats": {"$gte": request.seats_required}},
            {"$inc": {"remaining_seats": -request.seats_required}, "$set": {"updated_at": datetime.utcnow()}},
            return_document=ReturnDocument.AFTER
        )
        
        if result and result.get("remaining_seats", 0) <= 0:
            spatial_grid.remove_pool(pool.pool_id)
            
        return bool(result)