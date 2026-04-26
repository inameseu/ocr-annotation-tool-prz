from uuid import UUID

from pydantic import BaseModel, Field

from app.annotations.constants import AnnotationSource, AnnotationStatus
from app.exports.constants import ExportFormat


class ExportRequest(BaseModel):
    image_ids: list[UUID] | None = None
    formats: list[ExportFormat] = Field(min_length=1)
    status_filter: list[AnnotationStatus] | None = None
    source_filter: list[AnnotationSource] | None = None
    include_images: bool = True
