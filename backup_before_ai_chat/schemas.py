from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict

class RegisterIn(BaseModel):
    login_number: str = Field(min_length=3, max_length=80)
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(default="Raegan", min_length=1, max_length=100)

class LoginIn(BaseModel):
    login_number: str
    password: str

class UserOut(BaseModel):
    id: int
    login_number: str
    display_name: str
    model_config = ConfigDict(from_attributes=True)

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut

class RecordIn(BaseModel):
    category: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=180)
    details: str = Field(default="", max_length=10000)

class RecordOut(RecordIn):
    id: int
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)

class ResetIn(BaseModel):
    login_number: str

class AIRequest(BaseModel):
    instruction: str = Field(min_length=3, max_length=2000)

class AIPreview(BaseModel):
    action: str
    record_id: int | None = None
    category: str | None = None
    title: str | None = None
    details: str | None = None
    explanation: str

class AIApproveIn(AIPreview):
    pass
