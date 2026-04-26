from pathlib import Path
from uuid import UUID

from fastapi.concurrency import run_in_threadpool
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.annotations.constants import AnnotationSource, AnnotationStatus, AnnotationType
from app.annotations.models import Annotation
from app.database import async_session
from app.events.broadcaster import Event, broadcaster
from app.images import storage as image_storage
from app.images.models import Image
from app.ocr.config import ocr_settings
from app.ocr.constants import PADDLE_SUPPORTED_SUFFIXES
from app.ocr.exceptions import OcrUnavailable

_paddle_cache: dict[tuple[str, str], object] = {}


def _get_paddle_ocr(lang: str):
    try:
        from paddleocr import PaddleOCR  # noqa: PLC0415
    except ImportError:
        raise OcrUnavailable()
    variant = ocr_settings.OCR_MODEL_VARIANT
    if variant not in {"mobile", "server"}:
        variant = "mobile"
    key = (variant, lang)
    cached = _paddle_cache.get(key)
    if cached is not None:
        return cached
    instance = PaddleOCR(
        lang=lang,
        text_detection_model_name=f"PP-OCRv5_{variant}_det",
        text_recognition_model_name=f"PP-OCRv5_{variant}_rec",
        use_doc_orientation_classify=True,
        use_doc_unwarping=False,
        use_textline_orientation=True,
    )
    _paddle_cache[key] = instance
    return instance


def _inverse_rotation_matrix(angle: int, w: int, h: int):
    import cv2  # noqa: PLC0415
    import numpy as np  # noqa: PLC0415

    center = (w / 2, h / 2)
    mat = cv2.getRotationMatrix2D(center, angle, 1.0)
    cos = np.abs(mat[0, 0])
    sin = np.abs(mat[0, 1])
    new_w = int((h * sin) + (w * cos))
    new_h = int((h * cos) + (w * sin))
    mat[0, 2] += (new_w - w) / 2
    mat[1, 2] += (new_h - h) / 2
    return cv2.invertAffineTransform(mat)


def _run_ocr(image_path: Path, lang: str) -> list[dict]:
    ocr = _get_paddle_ocr(lang)
    results = ocr.predict(str(image_path))
    rows = []
    if not results:
        return rows
    result = results[0]
    polys = result.get("rec_polys") or []
    texts = result.get("rec_texts") or []
    scores = result.get("rec_scores") or []

    inv_mat = None
    doc_pre = result.get("doc_preprocessor_res") or {}
    angle = doc_pre.get("angle", 0) or 0
    if angle > 0:
        input_img = doc_pre.get("input_img")
        if input_img is not None:
            h, w = input_img.shape[:2]
            inv_mat = _inverse_rotation_matrix(angle, w, h)

    for poly, text, score in zip(polys, texts, scores):
        if inv_mat is not None:
            points = []
            for pt in poly:
                px, py = float(pt[0]), float(pt[1])
                ox = float(inv_mat[0, 0] * px + inv_mat[0, 1] * py + inv_mat[0, 2])
                oy = float(inv_mat[1, 0] * px + inv_mat[1, 1] * py + inv_mat[1, 2])
                points.append({"x": ox, "y": oy})
        else:
            points = [{"x": float(pt[0]), "y": float(pt[1])} for pt in poly]
        rows.append({"points": points, "ocr_text": text, "confidence": float(score)})
    return rows


async def run_ocr_job(
    session: AsyncSession,
    *,
    image: Image,
    min_confidence: float,
    job_id: UUID,
    lang: str,
) -> int:
    original_path = image_storage.get_file_path(image.image_dir, image.original_name)
    display_path = image_storage.get_display_path(image.image_dir)
    if original_path.suffix.lower() in PADDLE_SUPPORTED_SUFFIXES:
        image_path = original_path
    elif display_path.exists():
        image_path = display_path
    else:
        await broadcaster.publish(
            Event(
                type="ocr_failed",
                data={
                    "image_id": str(image.uuid),
                    "job_id": str(job_id),
                    "error": f"Unsupported image format: {original_path.suffix}. WebP variant not yet generated.",
                },
            )
        )
        raise OcrUnavailable()

    await broadcaster.publish(Event(type="ocr_started", data={"image_id": str(image.uuid), "job_id": str(job_id)}))

    try:
        rows = await run_in_threadpool(_run_ocr, image_path, lang)
    except OcrUnavailable:
        await broadcaster.publish(
            Event(
                type="ocr_failed",
                data={"image_id": str(image.uuid), "job_id": str(job_id), "error": "PaddleOCR not installed"},
            )
        )
        raise

    await session.execute(delete(Annotation).where(Annotation.image_uuid == image.uuid))

    created = 0
    for row in rows:
        if row["confidence"] < min_confidence:
            continue
        annotation = Annotation(
            image_uuid=image.uuid,
            type=AnnotationType.RECT,
            points=row["points"],
            ocr_text=row["ocr_text"],
            confidence=row["confidence"],
            source=AnnotationSource.OCR,
            status=AnnotationStatus.PENDING,
        )
        session.add(annotation)
        created += 1

    await session.commit()

    await broadcaster.publish(
        Event(
            type="ocr_done",
            data={"image_id": str(image.uuid), "job_id": str(job_id), "annotations_created": created},
        )
    )
    return created


async def run_ocr_job_detached(
    *,
    image_uuid: UUID,
    min_confidence: float,
    job_id: UUID,
    lang: str,
) -> int:
    async with async_session() as session:
        result = await session.execute(select(Image).where(Image.uuid == image_uuid))
        image = result.scalar_one()
        return await run_ocr_job(
            session,
            image=image,
            min_confidence=min_confidence,
            job_id=job_id,
            lang=lang,
        )
