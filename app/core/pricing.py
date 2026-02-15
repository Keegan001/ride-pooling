class PricingEngine:
    def __init__(
        self, 
        base_rate: float = 5.0, 
        per_km_rate: float = 1.5,
        surge_threshold: int = 80 # RPS threshold for surge
    ):
        self.base_rate = base_rate
        self.per_km_rate = per_km_rate
        self.surge_threshold = surge_threshold

    def calculate_fare(
        self, 
        distance_km: float, 
        current_rps: int, 
        is_pooled: bool
    ) -> float:
        """
        Implements Dynamic Pricing Formula (Requirement #20).
        """
        # 1. Start with Distance-based Pricing
        fare = self.base_rate + (distance_km * self.per_km_rate)

        # 2. Apply Surge Pricing based on demand (Requirement #11, #12)
        if current_rps > self.surge_threshold:
            # Simple linear surge: 1.0 + (excess_rps / 100)
            surge_multiplier = 1.0 + ((current_rps - self.surge_threshold) / 100)
            fare *= min(surge_multiplier, 3.0) # Cap surge at 3x

        # 3. Apply Pooling Discount (Requirement #6)
        if is_pooled:
            # Standard 25% discount for sharing
            fare *= 0.75

        return round(fare, 2)