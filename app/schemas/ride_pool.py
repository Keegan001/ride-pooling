from typing import List
from pydantic import BaseModel
from .helper import Location

class RidePoolResponse(BaseModel):
    pool_id: int
    cab_id: int
    passenger_ids: List[int] = []
    # Minimize total travel deviation (Requirement #8)
    total_deviation_km: float
    # The optimized sequence of stops for the driver
    optimized_route: List[Location] 
    remaining_seats: int
    remaining_luggage_capacity: int
    shared_fare: float = 0.0
    is_active: bool = True