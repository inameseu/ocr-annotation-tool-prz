import shutil
import uuid
from pathlib import Path

import aiofiles

from app.config import settings


def _ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def generate_image_dir() -> str:
    return uuid.uuid4().hex


def _original_filename(original_name: str) -> str:
    # Store every upload under `original{ext}` so a file literally named
    # "display.webp" or "thumb.webp" cannot collide with the generated variants.
    return f"original{Path(original_name).suffix.lower()}"


async def save_file(image_dir: str, original_name: str, data: bytes) -> Path:
    folder = _ensure_dir(settings.UPLOAD_DIR / image_dir)
    path = folder / _original_filename(original_name)
    async with aiofiles.open(path, "wb") as f:
        await f.write(data)
    return path


def get_file_path(image_dir: str, original_name: str) -> Path:
    return settings.UPLOAD_DIR / image_dir / _original_filename(original_name)


def get_display_path(image_dir: str) -> Path:
    return settings.UPLOAD_DIR / image_dir / "display.webp"


def get_thumb_path(image_dir: str) -> Path:
    return settings.UPLOAD_DIR / image_dir / "thumb.webp"


def delete_image_dir(image_dir: str) -> None:
    path = settings.UPLOAD_DIR / image_dir
    shutil.rmtree(path, ignore_errors=True)
