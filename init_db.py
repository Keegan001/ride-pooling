#!/usr/bin/env python3
"""
Database initialization script to create test data
"""
from sqlmodel import Session
from app.models.ride import engine, User, Cab, RidePool
from app.schemas.helper import Location

def create_test_data():
    """Create test users, cabs, and ride pools"""
    with Session(engine) as session:
        # Create test users
        users = [
            User(name="John Doe", email="john@example.com"),
            User(name="Jane Smith", email="jane@example.com"),
            User(name="Bob Wilson", email="bob@example.com")
        ]
        
        for user in users:
            session.add(user)
        
        # Create test cabs
        cabs = [
            Cab(
                license_plate="NYC-001",
                max_seats=4,
                max_luggage=3,
                current_lat=40.7128,
                current_lng=-74.0060,
                is_active=True
            ),
            Cab(
                license_plate="NYC-002", 
                max_seats=4,
                max_luggage=3,
                current_lat=40.7589,
                current_lng=-73.9851,
                is_active=True
            )
        ]
        
        for cab in cabs:
            session.add(cab)
        
        session.commit()
        
        # Create test ride pools
        import json
        pools = [
            RidePool(
                cab_id=1,
                current_route=json.dumps([
                    {"latitude": 40.7128, "longitude": -74.0060, "address": "Airport Terminal 1"},
                    {"latitude": 40.7589, "longitude": -73.9851, "address": "Times Square"}
                ]),
                total_deviation_km=15.2,
                remaining_seats=2,
                remaining_luggage_capacity=2,
                status="matching"
            ),
            RidePool(
                cab_id=2,
                current_route=json.dumps([
                    {"latitude": 40.7128, "longitude": -74.0060, "address": "Airport Terminal 2"},
                    {"latitude": 40.7505, "longitude": -73.9934, "address": "Central Park"}
                ]),
                total_deviation_km=12.8,
                remaining_seats=3,
                remaining_luggage_capacity=1,
                status="matching"
            )
        ]
        
        for pool in pools:
            session.add(pool)
        
        session.commit()
        print("✅ Test data created successfully!")
        print(f"Created {len(users)} users, {len(cabs)} cabs, and {len(pools)} ride pools")

if __name__ == "__main__":
    print("Initializing database with test data...")
    create_test_data()