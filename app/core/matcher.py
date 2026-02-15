import math
from app.models.ride import RidePool
import redis.asyncio as redis
from typing import List, Optional, Tuple
from app.schemas.ride_request import RideRequestCreate
from app.schemas.ride_pool import RidePoolResponse
from app.schemas.helper import Location # Ensure this matches your file name
from sqlmodel import Session, select

# Initialize Redis (usually in a separate app/core/redis.py)
try:
    redis_client = redis.from_url("redis://localhost", decode_responses=True)
except:
    # Fallback to mock for testing
    from app.core.redis_mock import mock_redis
    redis_client = mock_redis

# Helper: Haversine distance to calculate KM between two points
def get_distance(loc1: Location, loc2: Location) -> float:
    # Requirement #8: Necessary for travel deviation calculations
    return math.sqrt((loc1.latitude - loc2.latitude)**2 + (loc1.longitude - loc2.longitude)**2) * 111

class MatchingEngine:
    def __init__(self, speed_kmh: float = 30.0):
        self.average_speed = speed_kmh

    async def find_best_pool(
        self, 
        request: RideRequestCreate, 
        active_pools: List[RidePool]
    ) -> Optional[RidePoolResponse]:
        """Requirement #8: Minimize total travel deviation."""
        best_pool = None
        min_extra_deviation = float('inf')

        for pool in active_pools:
            # Convert DB model to response schema
            import json
            current_route_data = json.loads(pool.current_route) if pool.current_route else []
            pool_response = RidePoolResponse(
                pool_id=pool.id,
                cab_id=pool.cab_id,
                total_deviation_km=pool.total_deviation_km,
                optimized_route=[Location(**loc) for loc in current_route_data],
                remaining_seats=pool.remaining_seats,
                remaining_luggage_capacity=pool.remaining_luggage_capacity
            )
            
            # 1. Requirement #7: Respect Seat and Luggage Constraints
            if not self._has_capacity(pool_response, request):
                continue

            # 2. Requirement #9: Simulate detour and check tolerance
            new_route, extra_km = self._calculate_optimized_detour(pool_response, request)
            extra_time_mins = (extra_km / self.average_speed) * 60

            # 3. New passenger tolerance check
            if extra_time_mins > request.detour_tolerance_minutes:
                continue

            # 4. Existing passenger tolerance check (Mocked for now)
            if not self._is_detour_okay_for_existing_members(pool_response, extra_time_mins):
                continue

            # 5. Optimization logic
            if extra_km < min_extra_deviation:
                min_extra_deviation = extra_km
                best_pool = pool_response
                best_pool.optimized_route = new_route
                best_pool.total_deviation_km += extra_km

        return best_pool

    def _has_capacity(self, pool, request) -> bool:
        return (pool.remaining_seats >= request.seats_required and 
                pool.remaining_luggage_capacity >= request.luggage_count)

    def _calculate_optimized_detour(self, pool, request) -> Tuple[List[Location], float]:
        """Simple Greedy approach: appends to route."""
        current_distance = self._get_route_total_distance(pool.optimized_route)
        new_route = pool.optimized_route + [request.pickup, request.destination]
        new_distance = self._get_route_total_distance(new_route)
        return new_route, (new_distance - current_distance)

    def _get_route_total_distance(self, route: List[Location]) -> float:
        total = 0.0
        for i in range(len(route) - 1):
            total += get_distance(route[i], route[i+1])
        return total

    def _is_detour_okay_for_existing_members(self, pool, extra_time) -> bool:
        # Placeholder: Real logic should fetch specific passenger tolerances
        return extra_time < 20.0

class ConcurrencySafeMatcher(MatchingEngine):
    """Requirement #18: Distributed locking strategy for concurrency safety."""
    async def book_seat_with_lock(
        self, 
        request: RideRequestCreate, 
        pool: RidePoolResponse,
        db: Session
    ) -> bool:
        lock_key = f"lock:pool:{pool.pool_id}"
        
        # Requirement #13: timeout=2 and sleep=0.01 keeps latency low
        async with redis_client.lock(lock_key, timeout=2, sleep=0.01):
            # Refresh capacity from DB to prevent race conditions (Double-Check)
            current_capacity = await self._get_latest_capacity(pool.pool_id, db)
            
            if current_capacity >= request.seats_required:
                return await self._update_pool_state(pool, request, db)
            
        return False

    async def _get_latest_capacity(self, pool_id: int, session: Session) -> int:
        """Requirement #39: Concurrency safety via direct DB lookup."""
        statement = select(RidePool).where(RidePool.id == pool_id)
        results = session.exec(statement)
        pool = results.one()
        return pool.remaining_seats

    async def _update_pool_state(self, pool_data: RidePoolResponse, request: RideRequestCreate, session: Session) -> bool:
        """Requirement #6: Update state after successful grouping."""
        import json
        db_pool = session.get(RidePool, pool_data.pool_id)
        if db_pool:
            db_pool.remaining_seats -= request.seats_required
            db_pool.remaining_luggage_capacity -= request.luggage_count
            db_pool.total_deviation_km = pool_data.total_deviation_km
            db_pool.current_route = json.dumps([loc.dict() for loc in pool_data.optimized_route])
            
            session.add(db_pool)
            session.commit()
            return True
        return False