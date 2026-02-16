#!/usr/bin/env python3
"""
Unified Test Suite for Smart Ride Pooling System
Supports:
1. Health Check
2. Functional Test (Single Request)
3. Moderate Load Test (100 concurrent)
4. Stress Test (10k requests)
"""
import argparse
import sys
import requests
import time
import asyncio
import aiohttp
from statistics import mean, median

BASE_URL = "http://127.0.0.1:8000"

# --- Synchronous Tests (Requests) ---

def test_health():
    """Verify system is online"""
    print("\n[TEST] Health Check...")
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=2)
        if response.status_code == 200:
            print(f" [PASS] System Online: {response.json()}")
            return True
        else:
            print(f" [WARN] Status {response.status_code}")
    except Exception as e:
        print(f" [FAIL] Connection error: {e}")
    return False

def test_single_request():
    """Test functionality with one request"""
    print("\n[TEST] Single Ride Request (Functional)...")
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
        latency = (time.perf_counter() - start) * 1000
        
        if response.status_code == 200:
            res_data = response.json()
            print(f" [PASS] Matched!")
            print(f"   Client Latency: {latency:.2f}ms")
            print(f"   Server Latency: {res_data.get('latency_ms', 'N/A')}ms")
            print(f"   Pool ID: {res_data.get('pool_id')}")
            return True
        else:
            print(f" [FAIL] Status {response.status_code}: {response.text}")
    except Exception as e:
        print(f" [FAIL] Request failed: {e}")
    return False

# --- Asynchronous Tests (Aiohttp) ---

async def send_async_request(session, i):
    url = f"{BASE_URL}/api/v1/rides/request"
    data = {
        "passenger_id": 1000 + i,
        "pickup": {"latitude": 40.7128, "longitude": -74.0060, "address": "JFK"},
        "destination": {"latitude": 40.7589, "longitude": -73.9851, "address": "Times Square"},
        "seats_required": 1,
        "luggage_count": 0,
        "detour_tolerance_minutes": 30
    }
    start = time.perf_counter()
    try:
        async with session.post(url, json=data) as response:
            await response.read()
            return {
                "status": response.status,
                "latency_ms": (time.perf_counter() - start) * 1000,
                "success": response.status == 200
            }
    except Exception as e:
        return {"status": 0, "latency_ms": 0, "success": False, "error": repr(e)}

async def run_load_test(total_requests, concurrency):
    print(f"\n[TEST] Load Test: {total_requests} requests (Concurrency: {concurrency})...")
    
    connector = aiohttp.TCPConnector(limit=concurrency, ttl_dns_cache=300)
    timeout = aiohttp.ClientTimeout(total=30)
    
    async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
        tasks = [send_async_request(session, i) for i in range(total_requests)]
        start_time = time.perf_counter()
        results = await asyncio.gather(*tasks)
        duration = time.perf_counter() - start_time

    successful = [r for r in results if r["status"] == 200]
    failed = [r for r in results if r["status"] != 200]
    
    print("-" * 40)
    print(f"Results ({duration:.2f}s):")
    print(f" Throughput:   {len(successful) / duration:.1f} req/sec")
    print(f" Success Rate: {len(successful)}/{total_requests} ({len(successful)/total_requests*100:.1f}%)")
    
    if successful:
        latencies = sorted([r["latency_ms"] for r in successful])
        p50 = latencies[int(len(latencies) * 0.50)]
        p95 = latencies[int(len(latencies) * 0.95)]
        print(f" Latency P50:  {p50:.2f} ms")
        print(f" Latency P95:  {p95:.2f} ms")
        
    if failed:
        print(f" Failures:     {len(failed)}")
        print(f" Sample Error: {failed[0].get('error') or failed[0].get('status')}")

def run_async_test(total, concurrency):
    # Windows Proactor check
    try:
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    except AttributeError:
        pass
    asyncio.run(run_load_test(total, concurrency))

# --- CLI ---

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ride Pooling System Test Suite")
    parser.add_argument("--health", action="store_true", help="Run health check")
    parser.add_argument("--single", action="store_true", help="Run single functional request")
    parser.add_argument("--stress", action="store_true", help="Run 10k user stress test")
    parser.add_argument("--all", action="store_true", help="Run all tests")
    
    args = parser.parse_args()
    
    # Default to help if no args
    if not any(vars(args).values()):
        parser.print_help()
        sys.exit(1)

    if args.health or args.all:
        test_health()
        
    if args.single or args.all:
        test_single_request()
        
    if args.stress or args.all:
        if args.all:
            # Pause briefly if running all
            time.sleep(2)
        # Use 100 concurrency for stability on local Windows
        run_async_test(10000, 100)
