@echo off
echo Starting GLUCO Full-Stack Application...
echo.

start "GLUCO Backend API" cmd /k "cd backend && python -m uvicorn app.main:app --host 127.0.0.1 --port 8000"

timeout /t 3 /nobreak >nul

start "GLUCO Frontend Web App" cmd /k "cd frontend && npm run dev -- --host 127.0.0.1 --port 5173"

echo Backend running on http://127.0.0.1:8000/docs
echo Frontend running on http://127.0.0.1:5173/
echo.
