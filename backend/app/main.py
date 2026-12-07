import os
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import select
from .database import Base, engine, get_db
from .models import User, ActivityRecord
from .schemas import RegisterIn, LoginIn, TokenOut, UserOut, RecordIn, RecordOut, ResetIn, AIRequest, AIPreview, AIApproveIn
from .auth import hash_password, verify_password, create_access_token, get_current_user
from .ai_service import build_preview, build_chat

Base.metadata.create_all(bind=engine)
app = FastAPI(title="Raegan Magical World API", version="1.0.0")
origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
app.add_middleware(CORSMiddleware, allow_origins=[origin], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.get("/")
def root():
    return {"message": "Raegan Magical World API is running"}

@app.post("/api/auth/register", response_model=TokenOut)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.login_number == data.login_number)):
        raise HTTPException(409, "Login number already exists")
    user = User(login_number=data.login_number, display_name=data.display_name, password_hash=hash_password(data.password))
    db.add(user); db.commit(); db.refresh(user)
    return {"access_token": create_access_token(user.id), "user": user}

@app.post("/api/auth/login", response_model=TokenOut)
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.login_number == data.login_number))
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(401, "Incorrect login number or password")
    return {"access_token": create_access_token(user.id), "user": user}

@app.post("/api/auth/reset-password")
def reset_password(data: ResetIn, db: Session = Depends(get_db)):
    # Safe demo response; real reset requires verified email/OTP and a one-time token.
    return {"message": "If the account exists, follow the password-reset process configured by your parent/administrator."}

@app.get("/api/auth/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user

@app.get("/api/records", response_model=list[RecordOut])
def list_records(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return list(db.scalars(select(ActivityRecord).where(ActivityRecord.owner_id == user.id).order_by(ActivityRecord.created_at.desc())))

@app.post("/api/records", response_model=RecordOut, status_code=201)
def create_record(data: RecordIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    record = ActivityRecord(**data.model_dump(), owner_id=user.id)
    db.add(record); db.commit(); db.refresh(record)
    return record

@app.put("/api/records/{record_id}", response_model=RecordOut)
def update_record(record_id: int, data: RecordIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    record = db.scalar(select(ActivityRecord).where(ActivityRecord.id == record_id, ActivityRecord.owner_id == user.id))
    if not record: raise HTTPException(404, "Record not found")
    for key, value in data.model_dump().items(): setattr(record, key, value)
    db.commit(); db.refresh(record)
    return record

@app.delete("/api/records/{record_id}")
def delete_record(record_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    record = db.scalar(select(ActivityRecord).where(ActivityRecord.id == record_id, ActivityRecord.owner_id == user.id))
    if not record: raise HTTPException(404, "Record not found")
    db.delete(record); db.commit()
    return {"message": "Record deleted"}

@app.post("/api/ai/preview", response_model=AIPreview)
async def ai_preview(data: AIRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    records = db.scalars(select(ActivityRecord).where(ActivityRecord.owner_id == user.id)).all()
    safe_records = [{"id": r.id, "category": r.category, "title": r.title, "details": r.details} for r in records]
    try:
        preview = await build_preview(data.instruction, safe_records)
    except Exception as exc:
        raise HTTPException(503, "AI is unavailable. Check that Ollama is running and the configured model is installed.") from exc
    if preview.action not in {"create", "update", "delete"}:
        raise HTTPException(422, preview.explanation or "Could not understand the instruction")
    if preview.action in {"update", "delete"}:
        match = db.scalar(select(ActivityRecord).where(ActivityRecord.id == preview.record_id, ActivityRecord.owner_id == user.id))
        if not match: raise HTTPException(422, "AI selected a record that does not exist in your account")
    if preview.action == "create" and not (preview.category and preview.title):
        raise HTTPException(422, "AI preview is missing a category or title")
    return preview

@app.post("/api/ai/approve")
def approve_ai_change(data: AIApproveIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if data.action == "create":
        if not data.category or not data.title: raise HTTPException(422, "Category and title are required")
        record = ActivityRecord(owner_id=user.id, category=data.category, title=data.title, details=data.details or "")
        db.add(record)
    elif data.action in {"update", "delete"}:
        record = db.scalar(select(ActivityRecord).where(ActivityRecord.id == data.record_id, ActivityRecord.owner_id == user.id))
        if not record: raise HTTPException(404, "Record not found")
        if data.action == "delete":
            db.delete(record)
        else:
            if data.category is not None: record.category = data.category
            if data.title is not None: record.title = data.title
            if data.details is not None: record.details = data.details
    else:
        raise HTTPException(422, "Unsupported action")
    db.commit()
    return {"message": "Approved change saved permanently", "action": data.action}


@app.post("/api/ai/chat")
async def ai_chat(data: AIRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    records = db.scalars(select(ActivityRecord).where(ActivityRecord.owner_id == user.id)).all()
    safe_records = [{"id": r.id, "category": r.category, "title": r.title, "details": r.details} for r in records]
    try:
        reply = await build_chat(data.instruction, safe_records)
    except Exception as exc:
        raise HTTPException(503, "AI is unavailable. Check that Ollama is running and the configured model is installed.") from exc
    return {"reply": reply}
