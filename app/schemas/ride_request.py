from pydantic import BaseModel, Field
from .helper import Location

class RideRequestCreate(BaseModel):
    passenger_id: int
    pickup: Location
    destination: Location
    # Seat and Luggage constraints (Requirement #7)
    seats_required: int = Field(..., gt=0, le=4)
    luggage_count: int = Field(..., ge=0, le=3) 
    # Max extra time this specific user allows (Requirement #9)
    detour_tolerance_minutes: float = 15.0