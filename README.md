# Raegan's Magical World 🐉

A child-friendly activity tracker built with React + Vite, FastAPI, SQLAlchemy and SQLite.

## Features
- Login, registration and password reset (demo reset flow; production email delivery is not configured).
- Activity dashboard with themed activity tiles and dynamic backgrounds.
- CRUD records stored permanently in SQLite.
- Natural-language AI preview using a local Ollama model. Nothing is written until the user approves.
- Per-user data ownership and JWT authentication.

## Requirements
- Python 3.10+
- Node.js 20+
- Optional: Ollama running locally for natural-language AI.

## 1. Start backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/WSL: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```
API docs: http://127.0.0.1:8000/docs

## 2. Start frontend
In another terminal:
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```
Open http://localhost:5173

## 3. Enable local AI (optional)
Install/start Ollama, then:
```bash
ollama pull qwen2.5-coder:7b
```
Set `OLLAMA_MODEL=qwen2.5-coder:7b` in `backend/.env`. The backend calls Ollama at `http://localhost:11434`.
If Ollama is unavailable, the AI preview endpoint returns a clear error; normal CRUD continues to work.

## Demo notes
- Register a user first, then log in.
- The password-reset endpoint is a development placeholder: it returns a generic success message and does not send email. Implement verified email/OTP delivery before production.
- Use a real, parent-approved photo for Raegan by replacing `frontend/public/images/raegan-avatar-placeholder.jpg`. The included avatar image is a generated illustrative placeholder, not a verified photo of Raegan.
- The generated blue-dragon artwork is in `frontend/public/images/blue-dragon.jpg`.
- For production, set a strong `SECRET_KEY`, use HTTPS, configure CORS narrowly, add rate limits, email verification, backups, and parental controls. Do not expose this app publicly with the development defaults.
