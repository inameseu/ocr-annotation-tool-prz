from pydantic import BaseModel

from app.auth.schemas import UserOut


class UserUpdate(BaseModel):
    name: str | None = None
    role: str | None = None


class UserListOut(BaseModel):
    items: list[UserOut]
    total: int
