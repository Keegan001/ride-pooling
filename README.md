# Smart Airport Ride Pooling System

A high-performance, asynchronous ride pooling engine designed to handle **10,000+ concurrent requests** with **sub-300ms latency**. 

Built with **FastAPI**, **MongoDB**, and a custom **In-Memory Spatial Grid** for lightning-fast geospatial matching.

## 🚀 Key Features

- **Extreme Performance**:
  - **Latency**: <5ms internal processing time, ~100ms end-to-end.
  - **Concurrency**: Tested with 10,000 active users (150+ RPS on a single node).
  - **Architecture**: Fully asynchronous non-blocking I/O.
  
- **Advanced Matching Algorithm**:
  - Replaces traditional Redis/Database geospatial queries with an **In-Memory Spatial Grid (DSA Approach)**.
  - **O(1)** Complexity for ride matching and pool lookups.
  - Zero network overhead for spatial queries.

- **Smart Dynamic Pricing**:
  - Real-time surge pricing based on demand (RPS).
  - Automated discounts for pooled rides.

- **Robust & Scalable**:
  - **Stateless API**: Horizontally scalable across multiple workers/servers.
  - **Database Optimized**: Connection pooling with MongoDB (Motor/Beanie).
  - **Windows Compatible**: Optimized for local development on Windows (loop policy fixes).

## 🛠️ Technology Stack

- **Framework**: FastAPI (Python 3.12+)
- **Database**: MongoDB (Async Motor driver + Beanie ODM)
- **Networking**: Uvicorn (ASGI Server), Aiohttp (Async Client)
- **Algorithms**: Custom Spatial Hashing / Grid Partitioning

## 📋 Prerequisites

- **Python 3.8+**
- **MongoDB** (Running locally on port 27017 or via Docker)

## 📦 Installation

1. **Clone the Repository**
   ```bash
   git clone https://github.com/yourusername/smart-ride-pooling.git
   cd smart-ride-pooling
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

## 🚀 Running the Application

### Option 1: Quick Start (Windows)
Use the included batch script to start the server with optimized settings:
```bash
start.bat
```

### Option 2: Manual Start
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4 --no-access-log
```

## 🧪 Testing & Verification

The project includes a unified test suite (`tests.py`) to verify health, functionality, and performance.

### Run All Tests
```bash
python tests.py --all
```

### Individual Test Options
- **Health Check**: `python tests.py --health`
- **Single Request**: `python tests.py --single`
- **Load Test (10k Users)**: `python tests.py --stress` (Simulates high concurrency)

## 📂 Project Structure

```
app/
├── api/
│   └── rides.py              # API Endpoints (Request, Status, Metrics)
├── config/
│   └── database.py           # MongoDB Connection Pooling
├── core/
│   ├── matcher.py            # Core Matching Logic (integrates SpatialGrid)
│   ├── pricing.py            # Dynamic Pricing Engine
│   └── spatial_grid.py       # ⭐ In-Memory Spatial Index (The "Secret Sauce")
├── models/
│   └── mongo_models.py       # Beanie/Pydantic Models
├── schemas/                  # Request/Response Schemas
└── main.py                   # App Entry Point

setup.py                      # Database Seeder
tests.py                      # Unified Test Suite
start.bat                     # Windows Startup Script
requirements.txt              # Dependencies
```

## 📡 API Documentation

Once the server is running, access the interactive API docs:

- **Swagger UI**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

## ⚖️ License

MIT License.
