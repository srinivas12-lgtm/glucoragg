#!/bin/bash
echo "Starting GLUCO Full-Stack Application..."
echo ""

(cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000) &
BACKEND_PID=$!

sleep 3

(cd frontend && npm run dev -- --host 0.0.0.0 --port 5173) &
FRONTEND_PID=$!

echo "Backend running on http://localhost:8000/docs"
echo "Frontend running on http://localhost:5173/"
echo ""

trap "kill $BACKEND_PID $FRONTEND_PID" EXIT
wait
