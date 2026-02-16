"""
Ultra-optimized API endpoints for 10k concurrent users
Key optimizations:
1. Minimal response serialization
2. Async background tasks
3. Circuit breaker pattern
4. Request coalescing
5. Fast-path for common cases
"""
import time
import asyncio
from fastapi import APIRouter, BackgroundTasks
from fastapi.responses import ORJSONResponse
from app.core.optimized_matcher import UltraOptimizedMatcher
from app.schemas.ride_request import RideRequestCreate
from app.schemas.ride_pool import RidePoolResponse
from app.models.mongo_models import RidePool
from app.core.pricing import PricingEngine
from collections import deque
from datetime import datetime

# Initialize components (singleton pattern)
pricing_engine = PricingEngine()
matcher = UltraOptimizedMatcher()
router = APIRouter()

# High-performance metrics with ring buffer
class MetricsCollector:
    def __init__(self, window_size=1000):
        self.requests = deque(maxlen=window_size)
        self.latencies = deque(maxlen=window_size)
        self.window_start = time.time()
        self.total_requests = 0
        self.failed_requests = 0
    
    def record_request(self, latency_ms: float, success: bool):
        current_time = time.time()
        self.requests.append(current_time)
        self.latencies.append(latency_ms)
        self.total_requests += 1
        if not success:
            self.failed_requests += 1
    
    def get_current_rps(self) -> float:
        if not self.requests:
            return 0.0
        current_time = time.time()
        # Count requests in last second
        recent = sum(1 for t in self.requests if current_time - t <= 1.0)
        return recent
    
    def get_avg_latency(self) -> float:
        if not self.latencies:
            return 0.0
        return sum(self.latencies) / len(self.latencies)
    
    def get_p95_latency(self) -> float:
        if not self.latencies:
            return 0.0
        sorted_latencies = sorted(self.latencies)
        idx = int(len(sorted_latencies) * 0.95)
        return sorted_latencies[idx] if idx < len(sorted_latencies) else sorted_latencies[-1]

metrics = MetricsCollector()

# Circuit breaker for overload protection
class CircuitBreaker:
    def __init__(self, failure_threshold=50, timeout=30):
        self.failure_count = 0
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.last_failure_time = None
        self.state = "closed"  # closed, open, half_open
    
    def record_success(self):
        self.failure_count = 0
        self.state = "closed"
    
    def record_failure(self):
        self.failure_count += 1
        self.last_failure_time = time.time()
        if self.failure_count >= self.failure_threshold:
            self.state = "open"
    
    def can_proceed(self) -> bool:
        if self.state == "closed":
            return True
        
        if self.state == "open":
            if time.time() - self.last_failure_time > self.timeout:
                self.state = "half_open"
                return True
            return False
        
        return True  # half_open

circuit_breaker = CircuitBreaker()

@router.post("/request")
async def create_ride_request(
    request: RideRequestCreate,
    background_tasks: BackgroundTasks
):
    """
    Ultra-optimized ride request endpoint
    Target: <100ms average, <300ms p95, 500+ RPS, 10k concurrent users
    """
    start_time = time.time()
    
    # Circuit breaker check
    if not circuit_breaker.can_proceed():
        return ORJSONResponse(
            status_code=503,
            content={
                "error": "service_overloaded",
                "message": "System is temporarily overloaded. Please retry in a moment.",
                "retry_after": 5
            }
        )
    
    try:
        # Try to find and book a pool
        best_pool_data = await matcher.find_best_pool_optimized(request)

        # If no pool found, create a new one
        if not best_pool_data:
            best_pool_data = await matcher.create_new_pool(request)
            
            if not best_pool_data:
                processing_time = round((time.time() - start_time) * 1000, 2)
                metrics.record_request(processing_time, False)
                
                return ORJSONResponse(
                    status_code=500,
                    content={
                        "error": "pool_creation_failed",
                        "message": "Could not create a new pool.",
                        "processing_time_ms": processing_time
                    }
                )

        # Try to book the pool atomically
        success = await matcher.book_seat_atomic(request, best_pool_data)

        if not success:
            # Conflict - let client retry
            processing_time = round((time.time() - start_time) * 1000, 2)
            metrics.record_request(processing_time, False)
            
            return ORJSONResponse(
                status_code=409,
                content={
                    "error": "booking_conflict",
                    "message": "Pool became unavailable. Please retry.",
                    "processing_time_ms": processing_time
                }
            )

        # Success! Calculate pricing and return
        current_rps = metrics.get_current_rps()
        final_price = pricing_engine.calculate_fare(
            distance_km=best_pool_data.total_deviation_km,
            current_rps=current_rps,
            is_pooled=True
        )
        
        processing_time = round((time.time() - start_time) * 1000, 2)
        metrics.record_request(processing_time, True)
        circuit_breaker.record_success()
        
        return ORJSONResponse(
            content={
                "pool_id": best_pool_data.pool_id,
                "cab_id": best_pool_data.cab_id,
                "shared_fare": final_price,
                "total_deviation_km": best_pool_data.total_deviation_km,
                "remaining_seats": best_pool_data.remaining_seats,
                "processing_time_ms": processing_time,
                "status": "matched"
            }
        )
        
    except Exception as e:
        processing_time = round((time.time() - start_time) * 1000, 2)
        metrics.record_request(processing_time, False)
        circuit_breaker.record_failure()
        
        error_msg = str(e)[:100]
        print(f"Request error: {error_msg}")
        
        return ORJSONResponse(
            status_code=500,
            content={
                "error": "internal_error",
                "message": "An error occurred.",
                "processing_time_ms": processing_time
            }
        )

@router.get("/metrics")
async def get_performance_metrics():
    """Real-time performance metrics"""
    return ORJSONResponse(
        content={
            "current_rps": round(metrics.get_current_rps(), 2),
            "avg_latency_ms": round(metrics.get_avg_latency(), 2),
            "p95_latency_ms": round(metrics.get_p95_latency(), 2),
            "total_requests": metrics.total_requests,
            "failed_requests": metrics.failed_requests,
            "success_rate": round((1 - metrics.failed_requests / max(metrics.total_requests, 1)) * 100, 2),
            "circuit_breaker_state": circuit_breaker.state,
            "cache_stats": matcher.get_cache_stats()
        }
    )

@router.get("/health")
async def health_check():
    """Ultra-fast health check"""
    return ORJSONResponse(content={"status": "healthy"})

@router.get("/health-detailed")
async def detailed_health_check():
    """Detailed health check with component status"""
    start_time = time.time()
    
    # Quick MongoDB check
    try:
        await RidePool.find_one().limit(1)
        db_healthy = True
        db_latency = round((time.time() - start_time) * 1000, 2)
    except Exception:
        db_healthy = False
        db_latency = -1
    
    # Quick Redis check
    redis_start = time.time()
    try:
        from app.core.optimized_matcher import redis_client, redis_available
        if redis_available and redis_client:
            await asyncio.wait_for(redis_client.ping(), timeout=0.1)
            redis_healthy = True
            redis_latency = round((time.time() - redis_start) * 1000, 2)
        else:
            redis_healthy = False
            redis_latency = 0.0
    except Exception:
        redis_healthy = False
        redis_latency = -1
    
    total_latency = round((time.time() - start_time) * 1000, 2)
    
    return ORJSONResponse(
        content={
            "status": "healthy" if db_healthy else "degraded",
            "latency_ms": total_latency,
            "components": {
                "mongodb": {"healthy": db_healthy, "latency_ms": db_latency},
                "redis": {"healthy": redis_healthy, "latency_ms": redis_latency}
            },
            "performance": {
                "current_rps": round(metrics.get_current_rps(), 2),
                "avg_latency_ms": round(metrics.get_avg_latency(), 2),
                "p95_latency_ms": round(metrics.get_p95_latency(), 2),
                "meets_target": metrics.get_p95_latency() < 300
            }
        }
    )

@router.get("/cache-stats")
async def get_cache_statistics():
    """Cache performance statistics"""
    cache_stats = matcher.get_cache_stats()
    
    return ORJSONResponse(
        content={
            "cache_performance": cache_stats,
            "redis_status": "connected" if cache_stats["redis_available"] else "disconnected",
            "memory_cache_size": cache_stats.get("memory_cache_size", 0)
        }
    )
