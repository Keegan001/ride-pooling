from fastapi import FastAPI
import uvicorn
from app.api import rides
from app.models.ride import engine
from sqlmodel import SQLModel

# Initialize FastAPI App
app = FastAPI(
    title="Smart Airport Ride Pooling API",
    description="Backend system for shared airport cabs with optimized routing and pricing.",
    version="1.0.0"
)

# Requirement #28: Create database tables on startup
@app.on_event("startup")
def on_startup():
    SQLModel.metadata.create_all(engine)

# Include the API routers from our modular directories
app.include_router(rides.router, prefix="/api/v1/rides", tags=["Rides"])

# Health check to verify latency and system status
@app.get("/health", tags=["System"])
async def health_check():
    return {"status": "healthy", "latency_target": "<300ms"}

if __name__ == "__main__":
    # Requirement #12 & #13: Running with a production-grade server
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)