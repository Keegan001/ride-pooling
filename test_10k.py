import asyncio
import aiohttp
import time
import random
from statistics import mean, median

# Configuration
TOTAL_REQUESTS = 10000
CONCURRENCY = 100
BASE_URL = "http://127.0.0.1:8000"

async def send_request(session, passenger_id):
    url = f"{BASE_URL}/api/v1/rides/request"
    data = {"passenger_id": passenger_id, "pickup": {"latitude": 40.7128, "longitude": -74.0060, "address": "JFK"}, "destination": {"latitude": 40.7589, "longitude": -73.9851, "address": "Times Square"}, "seats_required": 1, "luggage_count": 0, "detour_tolerance_minutes": 30}
    start = time.perf_counter()
    try:
        async with session.post(url, json=data) as response:
            await response.read()
            return {"status": response.status, "latency_ms": (time.perf_counter() - start) * 1000, "success": response.status == 200}
    except Exception as e:
        return {"status": 0, "latency_ms": 0, "success": False, "error": repr(e)}

async def main():
    print(f"Starting Load Test: {TOTAL_REQUESTS} requests with {CONCURRENCY} concurrency...")
    connector = aiohttp.TCPConnector(limit=CONCURRENCY, ttl_dns_cache=300)
    timeout = aiohttp.ClientTimeout(total=30)
    async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
        tasks = [send_request(session, 10000 + i) for i in range(TOTAL_REQUESTS)]
        results = await asyncio.gather(*tasks)
    
    successful = [r for r in results if r["status"] == 200]
    failed = [r for r in results if r["status"] != 200]
    
    print("\n" + "="*50)
    print("LOAD TEST RESULTS (10k Users)")
    print("="*50)
    print(f"Total Requests: {TOTAL_REQUESTS}")
    print(f"Concurrency:    {CONCURRENCY}")
    print(f"Success Rate:   {len(successful)}/{TOTAL_REQUESTS} ({len(successful)/TOTAL_REQUESTS*100:.1f}%)")
    
    if successful:
        latencies = [r["latency_ms"] for r in successful]
        latencies.sort()
        p50 = latencies[int(len(latencies) * 0.50)]
        p95 = latencies[int(len(latencies) * 0.95)]
        p99 = latencies[int(len(latencies) * 0.99)]
        
        print(f"\nLatencies (Client-Side):")
        print(f"  Avg: {mean(latencies):.2f} ms")
        print(f"  P50: {p50:.2f} ms")
        print(f"  P95: {p95:.2f} ms")
        print(f"  P99: {p99:.2f} ms")
        
    if failed:
        print(f"\nFailed Requests: {len(failed)}")
        sample = failed[0]
        print(f"  Sample Status: {sample.get('status')}")
        print(f"  Sample Error:  {sample.get('error', 'N/A')}")

if __name__ == "__main__":
    # Windows ProactorEventLoop is required for high concurrency (>512 sockets)
    try:
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    except AttributeError:
        pass # Not on Windows
    asyncio.run(main())
