from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from app.core.matcher import ConcurrencySafeMatcher
from app.schemas.ride_request import RideRequestCreate
from app.schemas.ride_pool import RidePoolResponse
from app.models.ride import RidePool, get_session
from app.core.pricing import PricingEngine

# Initialize core engines
pricing_engine = PricingEngine()
matcher = ConcurrencySafeMatcher()
router = APIRouter()

@router.post("/request", response_model=RidePoolResponse)
async def create_ride_request(
    request: RideRequestCreate, 
    db: Session = Depends(get_session)
):
    # 1. Fetch available candidate pools (Requirement #11, #12)
    # This query is optimized by your SQL indexes
    statement = select(RidePool).where(RidePool.status == "matching")
    candidate_pools = db.exec(statement).all()

    # 2. Run matching logic (Requirement #8, #9)
    best_pool_data = await matcher.find_best_pool(request, candidate_pools)

    # 3. Logic: If no pool found, handle creating a NEW ride (Requirement #6)
    if not best_pool_data:
        # In a full implementation, you'd trigger a 'Spawn New Cab' service here
        raise HTTPException(
            status_code=404, 
            detail="No existing pool fits constraints. Please request a solo cab."
        )

    # 4. Calculate Dynamic Price (Requirement #20)
    # This must happen AFTER matching so we know the detour distance
    final_price = pricing_engine.calculate_fare(
        distance_km=best_pool_data.total_deviation_km, 
        current_rps=100,  # Real RPS would be fetched from Redis/Metrics
        is_pooled=True
    )
    best_pool_data.shared_fare = final_price

    # 5. Concurrency Safety: Redis Lock & DB Commit (Requirement #18, #27, #39)
    success = await matcher.book_seat_with_lock(request, best_pool_data, db)

    if not success:
        # Handling the race condition if another user took the seat during calculation
        raise HTTPException(
            status_code=409, 
            detail="The selected pool filled up. Please try again."
        )

    return best_pool_data