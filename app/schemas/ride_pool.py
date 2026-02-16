from typing import List
from pydantic import BaseModel
from .helper import Location

class RidePoolResponse(BaseModel):
    pool_id: str  # MongoDB ObjectId as string
    cab_id: str  # MongoDB ObjectId as string
    passenger_ids: List[str] = []  # MongoDB ObjectIds as strings
    # Minimize total travel deviation (Requirement #8)
    total_deviation_km: float
    # The optimized sequence of stops for the driver
    optimized_route: List[Location] 
    remaining_seats: int
    remaining_luggage_capacity: int
    shared_fare: float = 0.0
    is_active: bool = True