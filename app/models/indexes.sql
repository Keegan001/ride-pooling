-- Index for rapid cab availability lookups
-- Requirement #11 & #12: Performance at scale
CREATE INDEX idx_cab_status_active ON cab (is_active) WHERE is_active = TRUE;

-- Index for finding matching pools quickly
-- Requirement #38: Database modeling and indexing
CREATE INDEX idx_ridepool_status ON ridepool (status) WHERE status = 'matching';

-- Compound index for ride history lookups by user
CREATE INDEX idx_ridepool_cab_id_status ON ridepool (cab_id, status);

-- PostGIS Geospatial Index (Highly Recommended for <300ms latency)
-- This allows $O(log N)$ searches for nearby cabs instead of $O(N)$
CREATE INDEX idx_cab_location_gist ON cab USING GIST (
    ll_to_earth(current_lat, current_lng)
);