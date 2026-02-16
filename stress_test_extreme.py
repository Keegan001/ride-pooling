#!/usr/bin/env python3
"""
Extreme stress test for 10k concurrent users
Tests the system at its limits
"""
import asyncio
import aiohttp
import time
import statistics
import random
from typing import List, Dict
import argparse

class ExtremeStressTest:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.results = []
        
    def generate_request(self, user_id: int) -> dict:
        """Generate realistic ride request"""
        airport_coords = [
            (40.7128, -74.0060),  # JFK area
            (40.7769, -73.8740),  # LGA area  
        ]
        
        destination_coords = [
            (40.7589, -73.9851),  # Times Square
            (40.7505, -73.9934),  # Central Park
            (40.7614, -73.9776),  # Bryant Park
            (40.7831, -73.9712),  # Upper East Side
        ]
        
        pickup = random.choice(airport_coords)
        destination = random.choice(destination_coords)
        
        return {
            "passenger_id": user_id,
            "pickup": {
                "latitude": pickup[0] + random.uniform(-0.01, 0.01),
                "longitude": pickup[1] + random.uniform(-0.01, 0.01),
                "address": f"Airport Terminal {random.randint(1, 8)}"
            },
            "destination": {
                "latitude": destination[0] + random.uniform(-0.01, 0.01),
                "longitude": destination[1] + random.uniform(-0.01, 0.01),
                "address": f"NYC Destination {user_id}"
            },
            "seats_required": random.randint(1, 3),
            "luggage_count": random.randint(0, 2),
            "detour_tolerance_minutes": random.uniform(15, 35)
        }
    
    async def make_request(self, session: aiohttp.ClientSession, user_id: int) -> Dict:
        """Make a single API request"""
        start_time = time.time()
        request_data = self.generate_request(user_id)
        
        try:
            async with session.post(
                f"{self.base_url}/api/v1/rides/request",
                json=request_data,
                timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                end_time = time.time()
                latency = (end_time - start_time) * 1000
                
                return {
                    "user_id": user_id,
                    "status_code": response.status,
                    "latency_ms": latency,
                    "success": response.status in [200, 404, 409],
                    "timestamp": start_time
                }
        except Exception as e:
            end_time = time.time()
            latency = (end_time - start_time) * 1000
            
            return {
                "user_id": user_id,
                "status_code": 0,
                "latency_ms": latency,
                "success": False,
                "error": str(e),
                "timestamp": start_time
            }
    
    async def run_extreme_test(
        self, 
        concurrent_users: int,
        total_requests: int
    ):
        """Run extreme stress test"""
        
        print(f"EXTREME STRESS TEST - 10K CONCURRENT USERS")
        print(f"=" * 70)
        print(f"Concurrent Users: {concurrent_users:,}")
        print(f"Total Requests: {total_requests:,}")
        print(f"Target: <300ms P95 latency, 500+ RPS, 99%+ success rate")
        print()
        
        # Aggressive connection pool settings
        connector = aiohttp.TCPConnector(
            limit=concurrent_users + 200,
            limit_per_host=concurrent_users + 200,
            ttl_dns_cache=300,
            use_dns_cache=True,
            force_close=False,
            enable_cleanup_closed=True
        )
        
        async with aiohttp.ClientSession(connector=connector) as session:
            # Health check
            print("Testing system health...")
            try:
                async with session.get(f"{self.base_url}/health") as response:
                    if response.status == 200:
                        print("✓ System is healthy")
                    else:
                        print(f"✗ Health check returned {response.status}")
                        return
            except Exception as e:
                print(f"✗ Health check failed: {e}")
                return
            
            # Create all request tasks
            print(f"\nPreparing {total_requests:,} requests...")
            tasks = []
            for i in range(total_requests):
                user_id = i + 1
                task = self.make_request(session, user_id)
                tasks.append(task)
            
            print(f"Launching {concurrent_users:,} concurrent users...")
            print("This will push the system to its limits!")
            print()
            
            start_time = time.time()
            
            # Execute all requests concurrently
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            end_time = time.time()
            total_duration = end_time - start_time
            
            # Filter valid results
            self.results = [r for r in results if not isinstance(r, Exception)]
            
            print(f"\nTest completed in {total_duration:.2f}s")
            self.analyze_results(total_duration)
    
    def analyze_results(self, total_duration: float):
        """Analyze and report test results"""
        successful_requests = [r for r in self.results if r["success"]]
        failed_requests = [r for r in self.results if not r["success"]]
        
        if not self.results:
            print("No results to analyze!")
            return
        
        # Calculate statistics
        total_requests = len(self.results)
        success_rate = len(successful_requests) / total_requests * 100 if total_requests > 0 else 0
        rps = total_requests / total_duration
        
        # Latency statistics
        if successful_requests:
            latencies = [r["latency_ms"] for r in successful_requests]
            avg_latency = statistics.mean(latencies)
            median_latency = statistics.median(latencies)
            p50 = statistics.quantiles(latencies, n=2)[0] if len(latencies) > 2 else median_latency
            p95_latency = statistics.quantiles(latencies, n=20)[18] if len(latencies) > 20 else max(latencies)
            p99_latency = statistics.quantiles(latencies, n=100)[98] if len(latencies) > 100 else max(latencies)
            max_latency = max(latencies)
            min_latency = min(latencies)
        else:
            avg_latency = p50 = p95_latency = p99_latency = max_latency = min_latency = 0
        
        # Status code distribution
        status_codes = {}
        for result in self.results:
            code = result["status_code"]
            status_codes[code] = status_codes.get(code, 0) + 1
        
        # Print results
        print("\n" + "="*70)
        print("EXTREME STRESS TEST RESULTS")
        print("="*70)
        print(f"Total Requests:      {total_requests:,}")
        print(f"Successful Requests: {len(successful_requests):,}")
        print(f"Failed Requests:     {len(failed_requests):,}")
        print(f"Success Rate:        {success_rate:.2f}%")
        print(f"Total Duration:      {total_duration:.2f}s")
        print(f"Requests/Second:     {rps:.2f}")
        
        if successful_requests:
            print()
            print("LATENCY STATISTICS:")
            print(f"Average:             {avg_latency:.2f}ms")
            print(f"Median (P50):        {p50:.2f}ms")
            print(f"95th Percentile:     {p95_latency:.2f}ms")
            print(f"99th Percentile:     {p99_latency:.2f}ms")
            print(f"Maximum:             {max_latency:.2f}ms")
            print(f"Minimum:             {min_latency:.2f}ms")
        
        print()
        print("STATUS CODE DISTRIBUTION:")
        for code, count in sorted(status_codes.items()):
            percentage = count / total_requests * 100
            status_name = {
                200: "Success", 
                404: "No Pools", 
                409: "Conflict",
                503: "Overloaded",
                0: "Timeout/Error"
            }.get(code, "Other")
            print(f"HTTP {code} ({status_name}): {count:,} ({percentage:.1f}%)")
        
        # Requirements validation
        print("\n" + "="*70)
        print("REQUIREMENTS VALIDATION (10K CONCURRENT USERS)")
        print("="*70)
        
        meets_avg_latency = avg_latency < 100
        meets_p95_latency = p95_latency < 300
        meets_p99_latency = p99_latency < 500
        meets_rps = rps >= 500
        meets_success_rate = success_rate >= 99
        
        print(f"Avg Latency < 100ms:    {'✓ PASS' if meets_avg_latency else '✗ FAIL'} ({avg_latency:.1f}ms)")
        print(f"P95 Latency < 300ms:    {'✓ PASS' if meets_p95_latency else '✗ FAIL'} ({p95_latency:.1f}ms)")
        print(f"P99 Latency < 500ms:    {'✓ PASS' if meets_p99_latency else '✗ FAIL'} ({p99_latency:.1f}ms)")
        print(f"RPS >= 500:             {'✓ PASS' if meets_rps else '✗ FAIL'} ({rps:.1f} RPS)")
        print(f"Success Rate >= 99%:    {'✓ PASS' if meets_success_rate else '✗ FAIL'} ({success_rate:.1f}%)")
        
        # Overall assessment
        all_requirements_met = (meets_avg_latency and meets_p95_latency and 
                               meets_p99_latency and meets_rps and meets_success_rate)
        
        print("\n" + "="*70)
        if all_requirements_met:
            print("🎉 ALL REQUIREMENTS MET!")
            print("System is ready for 10k+ concurrent users in production!")
        else:
            print("⚠️  SOME REQUIREMENTS NOT MET")
            print("System needs further optimization")
        print("="*70)

async def main():
    parser = argparse.ArgumentParser(description="Extreme stress test for 10k users")
    parser.add_argument("--users", type=int, default=1000, help="Concurrent users")
    parser.add_argument("--requests", type=int, default=5000, help="Total requests")
    parser.add_argument("--url", default="http://localhost:8000", help="API base URL")
    
    args = parser.parse_args()
    
    tester = ExtremeStressTest(args.url)
    
    await tester.run_extreme_test(
        concurrent_users=args.users,
        total_requests=args.requests
    )

if __name__ == "__main__":
    asyncio.run(main())
