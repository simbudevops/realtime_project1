# Stage 1: Build React frontend
FROM node:24-alpine AS frontend-build
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm install
COPY frontend/ .
RUN printf "VITE_API_URL=\n" > .env && npm run build

# Stage 2: Python backend
FROM python:3.12-slim
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATABASE_URL=sqlite:////app/data/raegan.db \
    FRONTEND_ORIGIN=http://localhost:8000 \
    OLLAMA_URL=http://host.docker.internal:11434 \
    OLLAMA_MODEL=qwen2.5-coder:7b

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ ./backend/
COPY --from=frontend-build /app/frontend/dist ./frontend/dist

# Mount frontend/dist so port 8000 serves both the React UI and /api/*
RUN python3 -c 'import re; p="backend/app/main.py"; c=open(p).read(); c=re.sub(r"@app\.get\(\"/\"\)\s*def root\(\):[^\n]*\n\s*return [^\n]*\n", "", c); open(p,"w").write("from fastapi.staticfiles import StaticFiles\n"+c+"\napp.mount(\"/\", StaticFiles(directory=\"frontend/dist\", html=True), name=\"static\")\n") if "StaticFiles" not in c else None'

RUN mkdir -p /app/data
VOLUME ["/app/data"]

EXPOSE 8000

CMD ["sh", "-c", "(python3 -c 'import os,urllib.request,json; urllib.request.urlopen(os.getenv(\"OLLAMA_URL\")+\"/api/generate\", json.dumps({\"model\":os.getenv(\"OLLAMA_MODEL\",\"qwen2.5-coder:7b\"),\"keep_alive\":\"30m\"}).encode())' >/dev/null 2>&1 &) && exec uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000"]
