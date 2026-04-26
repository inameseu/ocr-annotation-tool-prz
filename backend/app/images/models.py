from sqlalchemy import BigInteger, Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models import Base


class Image(Base):
    __tablename__ = "image"

    file_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    image_dir: Mapped[str] = mapped_column(String, nullable=False)
    original_name: Mapped[str] = mapped_column(String, nullable=False)
    width: Mapped[int | None] = mapped_column(Integer)
    height: Mapped[int | None] = mapped_column(Integer)
    file_size: Mapped[int | None] = mapped_column(BigInteger)
    mime_type: Mapped[str | None] = mapped_column(String)
    thumb_ready: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
