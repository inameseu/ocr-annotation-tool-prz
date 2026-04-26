import uuid

from pydantic import BaseModel


class HeartbeatIn(BaseModel):
    image_uuid: uuid.UUID


class PresenceUser(BaseModel):
    user_uuid: uuid.UUID
    name: str | None = None
    email: str


class PresenceMap(BaseModel):
    by_image: dict[str, list[PresenceUser]]
