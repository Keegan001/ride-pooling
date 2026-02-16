from typing import Optional, List
from datetime import datetime
from beanie import Document
from pydantic import Field
from pymongo import IndexModel, ASCENDING, DESCENDING, GEOSPHERE

class User(Document):
    name: str
    email: str
    default_detour_tolerance: float = 15.0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Settings:
        name = "users"
        indexes = [
            IndexModel([("email", ASCENDING)], unique=True),
            IndexModel([("created_at", DESCENDING)])
        ]

class Cab(Document):
    license_plate: str
    max_seats: int = 4
    max_luggage: int = 3
    location: dict  # GeoJSON format: {"type": "Point", "coordinates": [lng, lat]}
    is_active: bool = True
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    
    class Settings:
        name = "cabs"
        indexes = [
            IndexModel([("license_plate", ASCENDING)], unique=True),
            IndexModel([("location", GEOSPHERE)]),  # 2dsphere for geospatial queries
            IndexModel([("is_active", ASCENDING)]),
            IndexModel([("last_updated", DESCENDING)])
        ]

class RidePool(Document):
    cab_id: str  # Reference to Cab document ID
    current_route: List[dict] = []  # List of location objects
    total_deviation_km: float = 0.0
    remaining_seats: int
    remaining_luggage_capacity: int
    status: str = "matching"  # matching, active, completed
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    location: dict = Field(default_factory=lambda: {"type": "Point", "coordinates": [0, 0]}) # GeoJSON for query
    
    class Settings:
        name = "ride_pools"
        indexes = [
            # Compound index for fast matching queries
            IndexModel([
                ("status", ASCENDING),
                ("remaining_seats", DESCENDING),
                ("remaining_luggage_capacity", DESCENDING),
                ("created_at", ASCENDING)
            ]),
            IndexModel([("location", GEOSPHERE)]), # Geospatial index
            IndexModel([("cab_id", ASCENDING), ("status", ASCENDING)]),
            IndexModel([("status", ASCENDING)]),
            IndexModel([("created_at", DESCENDING)])
        ]

class RideRequest(Document):
    passenger_id: str  # Reference to User document ID
    pool_id: Optional[str] = None  # Reference to RidePool document ID
    pickup_location: dict  # GeoJSON format
    pickup_address: Optional[str] = None
    dest_location: dict  # GeoJSON format
    dest_address: Optional[str] = None
    seats_required: int
    luggage_count: int
    detour_tolerance_minutes: float
    status: str = "pending"  # pending, matched, completed, cancelled
    fare: Optional[float] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    matched_at: Optional[datetime] = None
    
    class Settings:
        name = "ride_requests"
        indexes = [
            IndexModel([("status", ASCENDING), ("created_at", DESCENDING)]),
            IndexModel([("passenger_id", ASCENDING), ("status", ASCENDING)]),
            IndexModel([("pool_id", ASCENDING)]),
            IndexModel([("pickup_location", GEOSPHERE)]),
            IndexModel([("dest_location", GEOSPHERE)])
        ]
