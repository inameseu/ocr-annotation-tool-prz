import asyncio
import hashlib
import logging
import zipfile
from io import BytesIO
from uuid import UUID

from fastapi import BackgroundTasks, UploadFile
from fastapi.responses import FileResponse
from PIL import Image as PILImage
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.annotations.constants import AnnotationSource, AnnotationStatus
from app.annotations.models import Annotation
from app.config import settings
from app.database import async_session
from app.events.broadcaster import Event, broadcaster
from app.exceptions import BadRequest
from app.images import storage
from app.images.constants import ImageStatus
from app.images.exceptions import FileTooLarge, ImageAlreadyExists, ImageNotFound, UnsupportedFileType
from app.images.models import Image
from app.images.schemas import ImageListOut, ImageOut

logger = logging.getLogger(__name__)

THUMB_WIDTH = 200
DISPLAY_QUALITY = 85
THUMB_QUALITY = 50


def _make_webp_variants(original_path_str: str, image_dir: str) -> tuple[int, int]:
    from pathlib import Path

    with PILImage.open(Path(original_path_str)) as img:
        img = img.convert("RGB")

        display_path = storage.get_display_path(image_dir)
        img.save(display_path, format="WEBP", quality=DISPLAY_QUALITY)

        ratio = THUMB_WIDTH / img.width
        thumb_size = (THUMB_WIDTH, max(1, int(img.height * ratio)))
        thumb = img.resize(thumb_size, PILImage.LANCZOS)
        thumb_path = storage.get_thumb_path(image_dir)
        thumb.save(thumb_path, format="WEBP", quality=THUMB_QUALITY)

    with PILImage.open(storage.get_display_path(image_dir)) as saved:
        return saved.size


async def _generate_webp_variants(image_uuid: UUID, image_dir: str, original_name: str) -> None:
    try:
        original_path = storage.get_file_path(image_dir, original_name)
        display_w, display_h = await asyncio.to_thread(
            _make_webp_variants, str(original_path), image_dir
        )

        async with async_session() as session:
            result = await session.execute(select(Image).where(Image.uuid == image_uuid))
            db_image = result.scalar_one_or_none()
            if db_image:
                db_image.thumb_ready = True
                db_image.width = display_w
                db_image.height = display_h
                await session.commit()

        await broadcaster.publish(
            Event(type="image_thumb_ready", data={"image_id": str(image_uuid)})
        )
    except Exception:
        logger.exception("WebP generation failed for image %s", image_uuid)


def _annotation_count_subqueries():
    total = (
        select(func.count(Annotation.uuid))
        .where(Annotation.image_uuid == Image.uuid)
        .correlate(Image)
        .scalar_subquery()
    )
    accepted = (
        select(func.count(Annotation.uuid))
        .where(
            Annotation.image_uuid == Image.uuid,
            Annotation.status == AnnotationStatus.ACCEPTED,
        )
        .correlate(Image)
        .scalar_subquery()
    )
    ocr = (
        select(func.count(Annotation.uuid))
        .where(
            Annotation.image_uuid == Image.uuid,
            Annotation.source == AnnotationSource.OCR,
        )
        .correlate(Image)
        .scalar_subquery()
    )
    return total, accepted, ocr


def _derive_status(annotation_count: int, accepted_count: int) -> ImageStatus:
    if annotation_count > 0 and accepted_count == annotation_count:
        return ImageStatus.LABELED
    return ImageStatus.PENDING


def _image_row_to_out(image: Image, annotation_count: int, accepted_count: int, ocr_count: int) -> ImageOut:
    return ImageOut.model_validate(image).model_copy(
        update={
            "status": _derive_status(annotation_count, accepted_count),
            "annotation_count": annotation_count,
            "accepted_count": accepted_count,
            "ocr_annotation_count": ocr_count,
        }
    )


async def get_image_by_uuid(session: AsyncSession, image_uuid: UUID) -> ImageOut | None:
    ann_total, ann_accepted, ann_ocr = _annotation_count_subqueries()
    result = await session.execute(
        select(Image, ann_total, ann_accepted, ann_ocr).where(Image.uuid == image_uuid)
    )
    row = result.first()
    if not row:
        return None
    image, total, accepted, ocr = row
    return _image_row_to_out(image, total or 0, accepted or 0, ocr or 0)


async def list_images(
    session: AsyncSession,
    *,
    status: ImageStatus | None = None,
    limit: int = 20,
    offset: int = 0,
) -> ImageListOut:
    ann_total, ann_accepted, ann_ocr = _annotation_count_subqueries()
    query = (
        select(Image, ann_total, ann_accepted, ann_ocr)
        .order_by(Image.created_at.desc())
    )
    count_query = select(func.count()).select_from(Image)

    if status == ImageStatus.LABELED:
        predicate = (ann_total > 0) & (ann_accepted == ann_total)
        query = query.where(predicate)
        count_query = count_query.where(predicate)
    elif status == ImageStatus.PENDING:
        predicate = (ann_total == 0) | (ann_accepted < ann_total)
        query = query.where(predicate)
        count_query = count_query.where(predicate)

    total = (await session.execute(count_query)).scalar() or 0
    query = query.offset(offset).limit(limit)
    result = await session.execute(query)
    rows = result.all()

    return ImageListOut(
        items=[_image_row_to_out(img, t or 0, a or 0, o or 0) for img, t, a, o in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


async def create_image(
    session: AsyncSession, *, file: UploadFile, background_tasks: BackgroundTasks
) -> ImageOut:
    content_type = file.content_type or "application/octet-stream"
    if content_type not in settings.ALLOWED_MIME_TYPES:
        raise UnsupportedFileType(content_type)

    data = await file.read()
    if len(data) > settings.MAX_FILE_SIZE:
        raise FileTooLarge()

    file_hash = hashlib.blake2b(data, digest_size=32).hexdigest()
    existing = await session.execute(select(Image).where(Image.file_hash == file_hash))
    if existing.scalar_one_or_none():
        raise ImageAlreadyExists()

    width, height = None, None
    try:
        with PILImage.open(BytesIO(data)) as img:
            width, height = img.size
    except Exception:
        pass

    original_name = file.filename or "upload.jpg"
    image_dir = storage.generate_image_dir()
    await storage.save_file(image_dir, original_name, data)

    image = Image(
        file_hash=file_hash,
        image_dir=image_dir,
        original_name=original_name,
        width=width,
        height=height,
        file_size=len(data),
        mime_type=content_type,
    )
    session.add(image)
    await session.commit()
    await session.refresh(image)

    background_tasks.add_task(_generate_webp_variants, image.uuid, image_dir, original_name)
    return ImageOut.model_validate(image)


async def delete_image(session: AsyncSession, *, image: ImageOut) -> None:
    result = await session.execute(select(Image).where(Image.uuid == image.uuid))
    db_image = result.scalar_one_or_none()
    if not db_image:
        raise ImageNotFound()

    storage.delete_image_dir(db_image.image_dir)
    await session.delete(db_image)
    await session.commit()


async def bulk_create_images(
    session: AsyncSession, *, file: UploadFile, background_tasks: BackgroundTasks
) -> list[ImageOut]:
    content_type = file.content_type or ""
    if content_type not in ("application/zip", "application/x-zip-compressed"):
        raise BadRequest(detail="Expected a ZIP file")

    data = await file.read()
    if not zipfile.is_zipfile(BytesIO(data)):
        raise BadRequest(detail="File is not a valid ZIP archive")

    created: list[ImageOut] = []
    with zipfile.ZipFile(BytesIO(data)) as zf:
        for entry in zf.infolist():
            if entry.is_dir():
                continue
            name = entry.filename.split("/")[-1]
            if not name:
                continue
            raw = zf.read(entry)
            mime_type = _guess_mime(name)
            if mime_type not in settings.ALLOWED_MIME_TYPES:
                continue

            file_hash = hashlib.blake2b(raw, digest_size=32).hexdigest()
            existing = await session.execute(select(Image).where(Image.file_hash == file_hash))
            if existing.scalar_one_or_none():
                continue

            width, height = None, None
            try:
                with PILImage.open(BytesIO(raw)) as img:
                    width, height = img.size
            except Exception:
                continue

            image_dir = storage.generate_image_dir()
            await storage.save_file(image_dir, name, raw)

            image = Image(
                file_hash=file_hash,
                image_dir=image_dir,
                original_name=name,
                width=width,
                height=height,
                file_size=len(raw),
                mime_type=mime_type,
            )
            session.add(image)
            await session.flush()
            await session.refresh(image)
            background_tasks.add_task(_generate_webp_variants, image.uuid, image_dir, name)
            created.append(ImageOut.model_validate(image))

    await session.commit()
    return created


def _guess_mime(filename: str) -> str:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return {
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "png": "image/png",
        "webp": "image/webp",
        "tiff": "image/tiff",
        "tif": "image/tiff",
        "avif": "image/avif",
    }.get(ext, "application/octet-stream")


async def get_image_file_response(session: AsyncSession, *, image: ImageOut) -> FileResponse:
    result = await session.execute(select(Image).where(Image.uuid == image.uuid))
    db_image = result.scalar_one_or_none()
    if not db_image:
        raise ImageNotFound()

    display_path = storage.get_display_path(db_image.image_dir)
    if display_path.exists():
        return FileResponse(path=display_path, media_type="image/webp")

    original_path = storage.get_file_path(db_image.image_dir, db_image.original_name)
    if not original_path.exists():
        raise ImageNotFound()
    return FileResponse(path=original_path, media_type=db_image.mime_type or "application/octet-stream")


async def get_image_thumb_response(session: AsyncSession, *, image: ImageOut) -> FileResponse:
    result = await session.execute(select(Image).where(Image.uuid == image.uuid))
    db_image = result.scalar_one_or_none()
    if not db_image:
        raise ImageNotFound()

    thumb_path = storage.get_thumb_path(db_image.image_dir)
    if not thumb_path.exists():
        raise ImageNotFound()
    return FileResponse(path=thumb_path, media_type="image/webp")
