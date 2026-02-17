# Smart Airport Ride Pooling System

A high-performance, asynchronous ride pooling engine designed to handle **10,000+ concurrent requests** with **sub-300ms latency**. 

Built with **FastAPI**, **MongoDB**, and a custom **In-Memory Spatial Grid** for lightning-fast geospatial matching.

## Key Features

- **Extreme Performance**:
  - **Availability**: 99.8% success rate with 10000 concurrent requests.
  - **Latency**: <5ms internal processing time, ~100ms end-to-end.
  - **Concurrency**: Tested with 10,000 active users (150+ RPS on a single node).
  - **Database Optimized**: Connection pooling with MongoDB (Motor/Beanie).
  
- **Advanced Matching Algorithm**:
  - Replaces traditional Redis/Database geospatial queries with an **In-Memory Spatial Grid**.
  - **O(1)** Complexity for ride matching and pool lookups.
  - Zero network overhead for spatial queries.

- **Smart Dynamic Pricing**:
  - Normal Pricing: base_rate + (dist * km_rate)
  - Surge Pricing: Normal fare * (surge_multiplier (capped at 3) )
  - surge_multiplier calculation: 1 + ((current_rps - surge_threshold) / 100)
  - Automated discounts for pooled rides. (flat 25%)

## Technology Stack

- **Framework**: FastAPI (Python 3.12+)
- **Database**: MongoDB (Async Motor driver + Beanie ODM)
- **Networking**: Uvicorn (ASGI Server), Aiohttp (Async Client)
- **Algorithms**: Custom Spatial Hashing / Grid Partitioning

## Key Assumptions

- **No Login**: Assumed that the user has logged in and is an authentic user.
- **Dynamic Detour**: We have systems in place to determine the detour threshold for each user.
- **Pricing Rate**: Fixed pricing rates, (see core/pricing.py for more info)

## Prerequisites

- **Python 3.8+**
- **MongoDB** (Running locally on port 27017 or via Docker)

## Installation

1. **Clone the Repository**
   ```bash
   git clone https://github.com/Keegan001/ride-pooling.git
   cd ride-pooling
   ```

2. **Create Virtual Environment**
   ```bash
   python -m venv .venv
   # Windows
   .venv\Scripts\activate
   # Linux/Mac
   source .venv/bin/activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize Database**
   Populate MongoDB with sample data (Users, Cabs, RidePools):
   ```bash
   python setup.py
   ```

## Running the Application

### Option 1: Quick Start (Windows)
Use the included batch script to start the server with optimized settings:
```bash
start.bat
```

### Option 2: Manual Start
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4 --no-access-log
```

## Testing & Verification

The project includes a unified test suite (`tests.py`) to verify health, functionality, and performance.

### Run All Tests
```bash
python tests.py --all
```

### Individual Test Options
- **Health Check**: `python tests.py --health`
- **Single Request**: `python tests.py --single`
- **Load Test (10k Users)**: `python tests.py --stress` (Simulates high concurrency)

## Project Structure

```
app/
├── api/
│   └── rides.py              # API Endpoints (Request, Status, Metrics)
├── config/
│   └── database.py           # MongoDB Connection Pooling
├── core/
│   ├── matcher.py            # Core Matching Logic (integrates SpatialGrid)
│   ├── pricing.py            # Dynamic Pricing Engine
│   └── spatial_grid.py       # ⭐ In-Memory Spatial Index
├── models/
│   └── mongo_models.py       # Beanie/Pydantic Models
├── schemas/                  # Request/Response Schemas
│   ├── cab.py
│   ├── helper.py
│   ├── pricing.py
│   ├── ride_pool.py
│   ├── ride_request.py
│   └── user.py
└── main.py                   # App Entry Point

setup.py                      # Database Seeder
tests.py                      # Unified Test Suite
start.bat                     # Windows Startup Script
requirements.txt              # Dependencies
```
## Performance Metrics
![Performance Metrics](metrics.png)

##  API Documentation

Once the server is running, access the interactive API docs:

- **Swagger UI**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)
