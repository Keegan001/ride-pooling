from typing import List, Optional
from datetime import datetime
from sqlmodel import SQLModel, Field, Relationship, create_engine, Session, Column
from sqlalchemy import JSON as SQLJSON

# Database setup
DATABASE_URL = "sqlite:///./ride_pooling.db"
engine = create_engine(DATABASE_URL, echo=True)

def get_session():
    with Session(engine) as session:
        yield session

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    email: str = Field(unique=True, index=True)
    # Requirement #9: Base tolerance for detour logic
    default_detour_tolerance: float = 15.0

class Cab(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    license_plate: str = Field(unique=True)
    # Requirement #7: Respect luggage and seat constraints
    max_seats: int = 4
    max_luggage: int = 3
    current_lat: float
    current_lng: float
    is_active: bool = Field(default=True, index=True)

class RidePool(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    cab_id: int = Field(foreign_key="cab.id")
    # Store the optimized sequence of stops as a JSON list of coordinates
    current_route: Optional[str] = Field(default="[]", sa_column=Column(SQLJSON))
    # Requirement #8: Field to track travel deviation
    total_deviation_km: float = 0.0
    remaining_seats: int
    remaining_luggage_capacity: int
    status: str = Field(default="matching", index=True) # matching, active, completed
    created_at: datetime = Field(default_factory=datetime.utcnow)