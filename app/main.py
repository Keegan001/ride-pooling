import os
import asyncio
from fastapi import FastAPI
import uvicorn
from app.api import rides
from app.config.database import connect_to_mongo, close_mongo_connection
from app.core.matcher import RideMatcher, init_grid

# Optimization: Use uvloop for faster event loop processing (Linux only)
try:
    import uvloop
    asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())
except ImportError:
    pass

app = FastAPI(
    title="Smart Airport Ride Pooling API",
    description="High performance ride pooling service",
    version="4.1.0"
)

@app.on_event("startup")
async def on_startup():
    """Warm up all connection pools"""
    await connect_to_mongo()
    await init_grid()
    print(">>> System Ready: Performance Mode Enabled (In-Memory Grid)")

@app.on_event("shutdown")
async def on_shutdown():
    await close_mongo_connection()

app.include_router(rides.router, prefix="/api/v1/rides", tags=["Rides"])

@app.get("/health")
async def health():
    return {"status": "online", "mode": "production"}

if __name__ == "__main__":
    # Settings for 10k concurrent users
    # Workers should be (2 * CPU cores) + 1
    workers = int(os.getenv("WORKERS", "9")) 
    port = int(os.getenv("PORT", "8000"))
    
    uvicorn.run(
        "app.main:app", 
        host="0.0.0.0", 
        port=port,
        workers=workers,
        loop="uvloop",
        http="httptools",
        access_log=False # Significant performance gain
    )