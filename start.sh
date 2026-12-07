#!/bin/bash
set -e

PROJECT_DIR="/home/silambarasan/project/live_project/raegan-magical-world"
BACKEND_DIR="$PROJECT_DIR/backend"
FRONTEND_DIR="$PROJECT_DIR/frontend"

cd "$BACKEND_DIR"
[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
[ -f .env ] || cp .env.example .env

echo "Starting FastAPI backend..."
uvicorn app.main:app --host 0.0.0.0 --port 8000 > backend.log 2>&1 &
BACKEND_PID=$!

trap 'kill "$BACKEND_PID" 2>/dev/null || true' EXIT

echo "Checking backend startup..."
for i in {1..20}; do
    if curl -fsS http://127.0.0.1:8000/docs >/dev/null; then
        echo "FastAPI backend is running!"
        break
    fi
    if ! kill -0 "$BACKEND_PID" 2>/dev/null; then
        echo "Backend failed to start. Error log:"
        cat backend.log
        exit 1
    fi
    sleep 1
done

if ! curl -fsS http://127.0.0.1:8000/docs >/dev/null; then
    echo "Backend is not responding. Error log:"
    cat backend.log
    exit 1
fi

cd "$FRONTEND_DIR"
[ -f .env ] || cp .env.example .env
npm install

echo "Starting React frontend..."
echo "Frontend: http://localhost:5173"
echo "Backend: http://localhost:8000"
echo "API Docs: http://localhost:8000/docs"

npm run dev -- --host 0.0.0.0
