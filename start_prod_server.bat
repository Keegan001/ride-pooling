@echo off
call .venv\Scripts\activate
set ENABLE_REDIS=false
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 4
