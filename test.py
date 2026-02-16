#!/usr/bin/env python3
"""
Refactored Test Suite for High-Performance Ride Pooling
Tests direct matching latency and concurrent RPS throughput.
"""
import requests
import time
import concurrent.futures

BASE_URL = "http://127.0.0.1:8000"

def test_health():
    """Verify system is online and ready for high-load"""
    print("Checking system health...")
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=2)
        if response.status_code == 200:
            print(f" [OK] System Healthy: {response.json()}")
            return True
        else:
            print(f" [WARN] System responded with status {response.status_code}")
    except Exception as e:
        print(f" [ERROR] Could not connect to server: {e}")
        print(" Tip: Ensure your FastAPI server is running (check for WinError 10022 in server logs)")
    return False

def test_single_request():
    """Test the low-latency fast-path matching"""
    print("\nTesting single ride request (Fast-Path)...")
    
    # Updated: passenger_id changed from string to integer to pass API validation
    data = {
        "passenger_id": 101, 
        "pickup": {"latitude": 40.7128, "longitude": -74.0060, "address": "JFK Airport"},
        "destination": {"latitude": 40.7589, "longitude": -73.9851, "address": "Times Square"},
        "seats_required": 1,
        "luggage_count": 1,
        "detour_tolerance_minutes": 20
    }
    
    start = time.perf_counter()
    try:
        response = requests.post(f"{BASE_URL}/api/v1/rides/request", json=data, timeout=5)
        end = time.perf_counter()
        client_latency = (end - start) * 1000
        
        if response.status_code == 200:
            res_data = response.json()
            print(f" [SUCCESS] Matched instantly!")
            print(f" Client Latency: {client_latency:.2f}ms")
            print(f" Server Latency: {res_data.get('latency_ms', 'N/A')}ms")
            print(f" Pool ID: {res_data.get('pool_id')}")
            print(f" Fare: ${res_data.get('fare', 0):.2f}")
            return True
        else:
            print(f" [FAILED] Status {response.status_code}: {response.text}")
    except Exception as e:
        print(f" [ERROR] Request failed: {e}")
    return False

def test_load_performance(total_requests=100, concurrent_workers=20):
    """Stress test to measure RPS and P95 latency"""
    print(f"\nStress Testing: {total_requests} requests with {concurrent_workers} concurrent workers...")
    
    # Updated: Using integer IDs for load testing
    def send_req(i):
        data = {
            "passenger_id": 1000 + i,
            "pickup": {"latitude": 40.7128, "longitude": -74.0060, "address": "JFK"},
            "destination": {"latitude": 40.7589, "longitude": -73.9851, "address": "Times Square"},
            "seats_required": 1,
            "luggage_count": 0,
            "detour_tolerance_minutes": 30
        }
        s = time.perf_counter()
        try:
            resp = requests.post(f"{BASE_URL}/api/v1/rides/request", json=data, timeout=5)
            e = time.perf_counter()
            if resp.status_code == 200:
                return (e - s) * 1000
        except:
            pass
        return None

    total_start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrent_workers) as executor:
        results = list(executor.map(send_req, range(total_requests)))
    total_end = time.perf_counter()

    latencies = [r for r in results if r is not None]
    duration = total_end - total_start
    
    if not latencies:
        print(" [ERROR] All load test requests failed. Check server connectivity.")
        return

    avg_lat = sum(latencies) / len(latencies)
    latencies.sort()
    p95_idx = int(len(latencies) * 0.95)
    p95 = latencies[p95_idx] if p95_idx < len(latencies) else latencies[-1]
    rps = len(latencies) / duration

    print(f" Results:")
    print(f"  Throughput: {rps:.1f} requests/sec")
    print(f"  Avg Latency: {avg_lat:.2f}ms")
    print(f"  P95 Latency: {p95:.2f}ms")
    print(f"  Success Rate: {len(latencies)}/{total_requests} ({len(latencies)/total_requests*100:.1f}%)")

    if p95 < 300:
        print(" [PASS] Target met: P95 latency is under 300ms.")
    else:
        print(" [FAIL] Target not met: P95 latency is over 300ms.")
        print(" Note: Redis timeout detected in your logs is likely causing this slowdown.")

if __name__ == "__main__":
    print("=" * 60)
    print(" RIDE POOLING TEST SUITE ")
    print("=" * 60)
    
    if test_health():
        if test_single_request():
            # Using slightly lower defaults for Windows local testing
            test_load_performance(total_requests=100, concurrent_workers=20)
    
    print("\n" + "=" * 60)