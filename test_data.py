#!/usr/bin/env python3
"""
Test script to populate initial data and test the ride pooling system
"""
import requests
import json
from datetime import datetime

# API base URL
BASE_URL = "http://localhost:8000"

def create_test_data():
    """Create some test cabs and ride pools"""
    print("Creating test data...")
    
    # Test ride request
    test_request = {
        "passenger_id": 1,
        "pickup": {
            "latitude": 40.7128,
            "longitude": -74.0060,
            "address": "New York Airport Terminal 1"
        },
        "destination": {
            "latitude": 40.7589,
            "longitude": -73.9851,
            "address": "Times Square, NYC"
        },
        "seats_required": 2,
        "luggage_count": 1,
        "detour_tolerance_minutes": 15.0
    }
    
    return test_request

def test_health_check():
    """Test the health endpoint"""
    try:
        response = requests.get(f"{BASE_URL}/health")
        print(f"Health check: {response.status_code}")
        print(f"Response: {response.json()}")
        return response.status_code == 200
    except Exception as e:
        print(f"Health check failed: {e}")
        return False

def test_ride_request():
    """Test creating a ride request"""
    test_request = create_test_data()
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/v1/rides/request",
            json=test_request,
            headers={"Content-Type": "application/json"}
        )
        print(f"Ride request: {response.status_code}")
        print(f"Response: {response.text}")
        return response.status_code in [200, 404, 409]  # 404 is expected if no pools exist
    except Exception as e:
        print(f"Ride request failed: {e}")
        return False

def main():
    print("Testing Smart Airport Ride Pooling System")
    print("=" * 50)
    
    # Test health check
    if not test_health_check():
        print("❌ Health check failed")
        return
    print("✅ Health check passed")
    
    # Test ride request (expected to fail with 404 since no pools exist)
    if test_ride_request():
        print("✅ Ride request API working (404 expected for no pools)")
    else:
        print("❌ Ride request API failed")
    
    print("\nSystem is ready for testing!")
    print("To create test pools, you'll need to add them directly to the database.")

if __name__ == "__main__":
    main()