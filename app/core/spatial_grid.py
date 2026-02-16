import math
from typing import List, Dict, Set, Tuple

class SpatialGrid:
    def __init__(self, cell_size_km: float = 1.0):
        self.cell_size_km = cell_size_km
        # Map: (grid_x, grid_y) -> Set[pool_id]
        self.grid: Dict[Tuple[int, int], Set[str]] = {}
        # Reverse Map: pool_id -> (grid_x, grid_y)
        self.pool_locations: Dict[str, Tuple[int, int]] = {}
        
        # Approximate conversion (1 degree lat ~= 111km)
        self.lat_per_km = 1 / 111.0
        
    def _get_grid_key(self, lat: float, lon: float) -> Tuple[int, int]:
        # Simple projection (sufficient for local city scale)
        # Adjust lon based on latitude (cos(lat)) for more accuracy if needed, 
        # but for fixed cell sizes in a city, generic grid is fine.
        x = int(lon / (self.cell_size_km * self.lat_per_km / math.cos(math.radians(lat))))
        y = int(lat / (self.cell_size_km * self.lat_per_km))
        return (x, y)

    def add_pool(self, pool_id: str, lat: float, lon: float):
        """Add or update a pool in the grid (O(1))"""
        # Remove if exists (to handle updates)
        if pool_id in self.pool_locations:
            self.remove_pool(pool_id)
            
        key = self._get_grid_key(lat, lon)
        if key not in self.grid:
            self.grid[key] = set()
        
        self.grid[key].add(pool_id)
        self.pool_locations[pool_id] = key

    def remove_pool(self, pool_id: str):
        """Remove a pool from the grid (O(1))"""
        if pool_id in self.pool_locations:
            key = self.pool_locations[pool_id]
            if key in self.grid:
                self.grid[key].discard(pool_id)
                if not self.grid[key]:
                    del self.grid[key]
            del self.pool_locations[pool_id]

    def find_nearby(self, lat: float, lon: float, radius_km: float = 3.0) -> List[str]:
        """Find pools in adjacent cells (O(1) given fixed radius)"""
        center_key = self._get_grid_key(lat, lon)
        radius_steps = int(math.ceil(radius_km / self.cell_size_km))
        
        nearby_pools = []
        
        # Check surrounding cells
        for dx in range(-radius_steps, radius_steps + 1):
            for dy in range(-radius_steps, radius_steps + 1):
                key = (center_key[0] + dx, center_key[1] + dy)
                if key in self.grid:
                    nearby_pools.extend(self.grid[key])
                    
        return nearby_pools
