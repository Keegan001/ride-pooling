#!/usr/bin/env python3
"""
Startup script for the Smart Airport Ride Pooling System
"""
import subprocess
import sys
import os

def check_dependencies():
    """Check if required packages are installed"""
    try:
        import fastapi
        import sqlmodel
        import uvicorn
        print("✅ Core dependencies found")
        return True
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("Please run: pip install -r requirements.txt")
        return False

def initialize_database():
    """Initialize database with test data"""
    try:
        from init_db import create_test_data
        create_test_data()
        return True
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        return False

def start_server():
    """Start the FastAPI server"""
    try:
        import uvicorn
        print("🚀 Starting Smart Airport Ride Pooling System...")
        print("📍 Server will be available at: http://localhost:8000")
        print("📖 API docs at: http://localhost:8000/docs")
        print("🔍 Health check at: http://localhost:8000/health")
        
        uvicorn.run(
            "app.main:app",
            host="0.0.0.0",
            port=8000,
            reload=True,
            log_level="info"
        )
    except Exception as e:
        print(f"❌ Server startup failed: {e}")

def main():
    print("Smart Airport Ride Pooling System - Startup")
    print("=" * 50)
    
    # Check dependencies
    if not check_dependencies():
        return
    
    # Initialize database
    print("\n📊 Initializing database...")
    if not initialize_database():
        return
    
    # Start server
    print("\n🚀 Starting server...")
    start_server()

if __name__ == "__main__":
    main()