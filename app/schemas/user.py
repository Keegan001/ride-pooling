from pydantic import BaseModel, Field

class UserResponse(BaseModel):
    id: int
    name: str
    default_detour_tolerance_min: float = Field(15.0, ge=0)