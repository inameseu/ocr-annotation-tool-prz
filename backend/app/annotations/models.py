import uuid as _uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.annotations.constants import AnnotationSource, AnnotationStatus
from app.models import Base


class Annotation(Base):
    __tablename__ = "annotation"

    image_uuid: Mapped[_uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("image.uuid", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    type: Mapped[str] = mapped_column(String, nullable=False)
    label: Mapped[str | None] = mapped_column(String)
    points: Mapped[list] = mapped_column(JSONB, nullable=False)
    ocr_text: Mapped[str | None] = mapped_column(String)
    confidence: Mapped[float | None] = mapped_column(Float)
    source: Mapped[str] = mapped_column(String, nullable=False, default=AnnotationSource.MANUAL)
    status: Mapped[str] = mapped_column(String, nullable=False, default=AnnotationStatus.PENDING, index=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
