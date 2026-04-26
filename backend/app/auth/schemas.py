import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr


class MagicLinkRequest(BaseModel):
    email: EmailStr


class VerifyTokenRequest(BaseModel):
    token: str


class UserOut(BaseModel):
    uuid: uuid.UUID
    email: str
    role: str
    name: str | None
    created_at: datetime
    last_login: datetime | None

    model_config = {"from_attributes": True}


class MessageResponse(BaseModel):
    message: str
