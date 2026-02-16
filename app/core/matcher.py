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
import redis.asyncio as redis

REDIS_GEO_KEY = "active_pools_geo"

redis_client: Optional[redis.Redis] = None

async def init_redis():
    """Initialize Redis with explicit IPv4 to bypass Windows localhost lag"""
    global redis_client
    raw_url = os.getenv("REDIS_URL", "redis://127.0.0.1:6379")
    redis_url = raw_url.replace("localhost", "127.0.0.1")
    
    # Close existing client if it exists (to prevent loop conflicts)
    if redis_client:
        try:
            await redis_client.aclose()
        except:
            pass
    
    try:
        pool = redis.ConnectionPool.from_url(
            redis_url,
            max_connections=100,
            decode_responses=True,
            socket_timeout=2.0,
            socket_connect_timeout=2.0,
            retry_on_timeout=False,
        )
        redis_client = redis.Redis(connection_pool=pool)
        await asyncio.wait_for(redis_client.ping(), timeout=1.0)
        print(f">>> Redis Ready: {redis_url}")
    except Exception as e:
        print(f">>> Redis Offline: {e}")
        redis_client = None

class RideMatcher:
    def __init__(self):
        self._cab_buffer = [] # L1 Local Buffer for Cabs
        self._last_buffer_refresh = datetime.utcnow()

    async def find_best_pool(self, request: RideRequestCreate) -> Optional[RidePoolResponse]:
        """Discovery using Redis Georadius for O(1) candidate lookup"""
        if not redis_client:
            pool = await self._fallback_db_search(request)
            return self._map_to_response(pool) if pool else None

        try:
            # 1. Geo-discovery in Redis (<5ms)
            nearby_ids = await asyncio.wait_for(
                redis_client.georadius(
                    REDIS_GEO_KEY, request.pickup.longitude, request.pickup.latitude, 5, "km"
                ), timeout=0.2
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
            
            if redis_client:
                asyncio.create_task(redis_client.geoadd(
                    REDIS_GEO_KEY, (request.pickup.longitude, request.pickup.latitude, str(new_pool.id))
                ))
            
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
        
        if result and result.get("remaining_seats", 0) <= 0 and redis_client:
            asyncio.create_task(redis_client.zrem(REDIS_GEO_KEY, pool.pool_id))
            
        return bool(result)