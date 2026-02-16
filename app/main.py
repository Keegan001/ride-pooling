from fastapi import FastAPI
import uvicorn
from app.api import optimized_rides
from app.config.database import connect_to_mongo, close_mongo_connection
import os

# Initialize FastAPI App with optimized settings
app = FastAPI(
    title="Smart Airport Ride Pooling API - Ultra-Optimized",
    description="Ultra-high-performance backend for 10k concurrent users with <300ms latency",
    version="4.0.0"
)

# Optimized startup
@app.on_event("startup")
async def on_startup():
    """Initialize with ultra-optimized settings"""
    await connect_to_mongo()
    
    # Initialize Redis with connection pooling
    from app.core.optimized_matcher import init_redis
    await init_redis()
    
    print("=" * 60)
    print("Smart Airport Ride Pooling System - ULTRA-OPTIMIZED")
    print("=" * 60)
    print("Target: <100ms avg, <300ms p95, 500+ RPS, 10k concurrent")
    print("Database: MongoDB (500 connection pool)")
    print("Cache: Redis (200 connection pool) + In-Memory")
    print("Optimizations: Vectorized math, early termination, batch ops")
    print("=" * 60)

@app.on_event("shutdown")
async def on_shutdown():
    """Clean shutdown"""
    await close_mongo_connection()

# Include optimized API router
app.include_router(optimized_rides.router, prefix="/api/v1/rides", tags=["Rides"])

# Enhanced health check for load balancers
@app.get("/health", tags=["System"])
async def health_check():
    """Fast health check for load balancers"""
    return {
        "status": "healthy", 
        "latency_target": "<300ms",
        "concurrent_users_target": 10000,
        "rps_target": 100
    }

# Root endpoint with system info
@app.get("/", tags=["System"])
async def root():
    """System information endpoint"""
    return {
        "service": "Smart Airport Ride Pooling API",
        "version": "2.0.0",
        "status": "optimized_for_10k_users",
        "features": [
            "High-performance matching engine",
            "Distributed Redis locking",
            "Database connection pooling",
            "Async/await processing",
            "Real-time metrics"
        ],
        "endpoints": {
            "ride_request": "/api/v1/rides/request",
            "metrics": "/api/v1/rides/metrics",
            "health": "/health",
            "detailed_health": "/api/v1/rides/health-detailed"
        }
    }

if __name__ == "__main__":
    # Production-ready server configuration
    workers = int(os.getenv("WORKERS", "4"))
    port = int(os.getenv("PORT", "8000"))
    
    print(f"Starting with {workers} workers on port {port}")
    uvicorn.run(
        "app.main:app", 
        host="0.0.0.0", 
        port=port,
        workers=workers if workers > 1 else None,
        reload=False,  # Disable reload in production
        access_log=True,
        log_level="info"
    )