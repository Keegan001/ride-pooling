from pydantic import BaseModel

class PriceQuote(BaseModel):
    ride_request_id: int
    base_fare: float
    # Formula components (Requirement #20)
    surge_multiplier: float = 1.0  # High RPS/Concurrency
    pool_discount: float = 0.0     # Incentive for sharing
    final_fare: float