from pydantic import BaseModel, Field
from .helper import Location

class RideRequestCreate(BaseModel):
    passenger_id: int
    pickup: Location
    destination: Location
    seats_required: int = Field(..., gt=0, le=4)
    luggage_count: int = Field(..., ge=0, le=3) 
    detour_tolerance_minutes: float = 15.0