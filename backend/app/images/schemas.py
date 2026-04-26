import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.images.constants import ImageStatus


class ImageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    uuid: uuid.UUID
    width: int | None = None
    height: int | None = None
    file_size: int | None = None
    mime_type: str | None = None
    status: ImageStatus = ImageStatus.PENDING
    thumb_ready: bool = False
    created_at: datetime
    annotation_count: int = 0
    accepted_count: int = 0
    ocr_annotation_count: int = 0


class ImageListOut(BaseModel):
    items: list[ImageOut]
    total: int
    limit: int
    offset: int
