#!/usr/bin/env python3
"""
Start the ride pooling system with MongoDB
"""
import os
import sys
import subprocess
import time

def check_mongodb():
    """Check if MongoDB is running"""
    try:
        from pymongo import MongoClient
        client = MongoClient("mongodb://localhost:27017", serverSelectionTimeoutMS=2000)
        client.server_info()
        print("✓ MongoDB is running")
        return True
    except Exception as e:
        print(f"✗ MongoDB is not running: {e}")
        return False

def start_system():
    """Start the ride pooling system"""
    
    print("=" * 60)
    print("Smart Airport Ride Pooling System - MongoDB Edition")
    print("=" * 60)
    
    # Check MongoDB
    if not check_mongodb():
        print("\nPlease start MongoDB first:")
        print("  Windows: net start MongoDB")
        print("  Mac/Linux: brew services start mongodb-community")
        print("  Docker: docker run -d -p 27017:27017 mongo:latest")
        sys.exit(1)
    
    # Initialize database
    print("\nInitializing database...")
    result = subprocess.run([sys.executable, "init_mongodb.py"])
    if result.returncode != 0:
        print("Failed to initialize database")
        sys.exit(1)
    
    # Start the API server
    print("\n" + "=" * 60)
    print("Starting API server...")
    print("=" * 60)
    
    workers = int(os.getenv("WORKERS", "4"))
    port = int(os.getenv("PORT", "8000"))
    
    print(f"Workers: {workers}")
    print(f"Port: {port}")
    print(f"API URL: http://localhost:{port}")
    print(f"Docs: http://localhost:{port}/docs")
    print("\nPress Ctrl+C to stop the server")
    print("=" * 60)
    
    # Start uvicorn
    subprocess.run([
        sys.executable, "-m", "uvicorn",
        "app.main:app",
        "--host", "0.0.0.0",
        "--port", str(port),
        "--workers", str(workers) if workers > 1 else "1",
        "--log-level", "info"
    ])

if __name__ == "__main__":
    try:
        start_system()
    except KeyboardInterrupt:
        print("\n\nShutting down...")
        sys.exit(0)
