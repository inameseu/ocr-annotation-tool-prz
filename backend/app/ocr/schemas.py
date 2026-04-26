import uuid

from pydantic import BaseModel


class OcrTrigger(BaseModel):
    min_confidence: float = 0.5


class OcrJobOut(BaseModel):
    job_id: uuid.UUID
    status: str
    image_id: uuid.UUID
