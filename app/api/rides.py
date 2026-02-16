import time
import asyncio
from fastapi import APIRouter, HTTPException
from fastapi.responses import ORJSONResponse
from app.core.matcher import RideMatcher
from app.schemas.ride_request import RideRequestCreate
from app.core.pricing import PricingEngine

router = APIRouter()
matcher = RideMatcher()
pricing = PricingEngine()

# Atomic metrics (No iteration for performance)
class RideMetrics:
    def __init__(self):
        self.count = 0
        self.total_latency = 0
        self.start_time = time.time()

    def record(self, ms: float):
        self.count += 1
        self.total_latency += ms

    def get_stats(self):
        uptime = time.time() - self.start_time
        return {
            "avg_rps": round(self.count / uptime, 2) if uptime > 0 else 0,
            "avg_latency_ms": round(self.total_latency / self.count, 2) if self.count > 0 else 0
        }

metrics = RideMetrics()

@router.post("/request")
async def request_ride(request: RideRequestCreate):
    """
    FAST-PATH: Direct matching without Celery overhead.
    This is necessary to hit <300ms budget.
    """
    start = time.perf_counter()
    
    try:
        # 1. Immediate Match Attempt (Async but in-process)
        best_pool = await matcher.find_best_pool(request)
        
        # 2. If no pool, create one immediately
        if not best_pool:
            best_pool = await matcher.create_new_pool(request)
            if not best_pool:
                raise HTTPException(status_code=503, detail="No cabs available")

        # 3. Atomic Booking
        success = await matcher.book_seat_atomic(request, best_pool)
        if not success:
             # High concurrency retry (if pool filled in last 5ms)
             return await request_ride(request)

        # 4. Final Fare Calculation
        fare = pricing.calculate_fare(
            distance_km=best_pool.total_deviation_km,
            current_rps=int(metrics.get_stats()["avg_rps"]),
            is_pooled=True
        )

        latency = (time.perf_counter() - start) * 1000
        metrics.record(latency)

        return ORJSONResponse({
            "status": "matched",
            "pool_id": best_pool.pool_id,
            "fare": fare,
            "latency_ms": round(latency, 2)
        })

    except Exception as e:
        return ORJSONResponse(status_code=500, content={"error": str(e)})

@router.get("/metrics")
async def get_metrics():
    return metrics.get_stats()