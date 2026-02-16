@echo off
echo ============================================================
echo Smart Airport Ride Pooling System - MongoDB Edition
echo ============================================================
echo.

REM Check if MongoDB is running
echo Checking MongoDB...
mongosh --eval "db.adminCommand('ping')" --quiet >nul 2>&1
if %errorlevel% neq 0 (
    echo MongoDB is not running!
    echo.
    echo Please start MongoDB first:
    echo   Option 1: net start MongoDB
    echo   Option 2: docker run -d -p 27017:27017 mongo:latest
    echo.
    pause
    exit /b 1
)
echo MongoDB is running
echo.

REM Initialize database
echo Initializing database...
python init_mongodb.py
if %errorlevel% neq 0 (
    echo Failed to initialize database
    pause
    exit /b 1
)
echo.

REM Start the server
echo ============================================================
echo Starting API server...
echo ============================================================
echo Workers: 4
echo Port: 8000
echo API URL: http://localhost:8000
echo Docs: http://localhost:8000/docs
echo.
echo Press Ctrl+C to stop the server
echo ============================================================
echo.

python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4 --log-level info

pause
