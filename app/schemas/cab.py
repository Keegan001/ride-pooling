from enum import Enum
from pydantic import BaseModel, Field
from .helper import Location

class CabStatus(str, Enum):
    IDLE = "idle"
    EN_ROUTE = "en_route"
    FULL = "full"

class CabResponse(BaseModel):
    id: int
    # Total vehicle capacity
    max_seats: int = 4
    max_luggage: int = 3
    # Current available space
    available_seats: int
    available_luggage: int
    status: CabStatus
    current_location: Location