@echo off
echo Starting Smart Airport Ride Pooling System...
echo.

REM Check MongoDB
mongosh --eval "db.adminCommand('ping')" --quiet >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: MongoDB is not running
    echo Please start MongoDB first
    pause
    exit /b 1
)

REM Check Redis/Memurai
memurai-cli ping >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Redis/Memurai is not running
    echo Please start Redis/Memurai first
    pause
    exit /b 1
)

echo [OK] Core Services detected.
echo.

REM Activate virtual environment
if exist .venv\Scripts\activate (
    call .venv\Scripts\activate
) else (
    echo ERROR: Virtual environment not found at .venv
    pause
    exit /b 1
)

REM Set optimization flags
set ENABLE_REDIS=true
set WORKERS=4


echo Starting API server...
echo.


REM Start API server with optimized settings
REM --no-access-log is used to reduce I/O overhead during high RPS
start "Ride Pooling Server" cmd /c "call .venv\Scripts\activate && uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers %WORKERS% --no-access-log"

echo.
echo System initialized! 
echo Dashboard: http://localhost:8000/docs
echo Metrics:   http://localhost:8000/api/v1/rides/metrics
echo.
echo Run "python test.py" to verify performance.
echo.