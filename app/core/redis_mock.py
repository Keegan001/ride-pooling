"""
Simple Redis mock for testing without Redis server
"""
import asyncio
from typing import Dict, Any
from contextlib import asynccontextmanager

class MockRedisLock:
    def __init__(self, key: str, timeout: float = 2.0, sleep: float = 0.01):
        self.key = key
        self.timeout = timeout
        self.sleep = sleep
        self._acquired = False
    
    async def __aenter__(self):
        # Simulate acquiring lock
        await asyncio.sleep(0.001)  # Minimal delay
        self._acquired = True
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        # Simulate releasing lock
        self._acquired = False

class MockRedis:
    def __init__(self):
        self._data: Dict[str, Any] = {}
    
    def lock(self, key: str, timeout: float = 2.0, sleep: float = 0.01):
        return MockRedisLock(key, timeout, sleep)
    
    async def set(self, key: str, value: Any):
        self._data[key] = value
    
    async def get(self, key: str):
        return self._data.get(key)
    
    async def delete(self, key: str):
        return self._data.pop(key, None)

# Create mock instance
mock_redis = MockRedis()