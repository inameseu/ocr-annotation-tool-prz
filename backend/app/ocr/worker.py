import logging
from uuid import UUID

from arq.connections import RedisSettings

from app.config import settings
from app.events.broadcaster import Event, broadcaster
from app.ocr import service as ocr_service
from app.ocr.config import ocr_settings

logger = logging.getLogger(__name__)


async def startup(ctx: dict) -> None:
    await broadcaster.start(settings.REDIS_URL, with_listener=False)
    try:
        ocr_service._get_paddle_ocr(ocr_settings.OCR_LANG)
        logger.info("PaddleOCR preloaded (variant=%s, lang=%s)", ocr_settings.OCR_MODEL_VARIANT, ocr_settings.OCR_LANG)
    except Exception as exc:
        logger.warning("PaddleOCR preload failed: %s", exc)


async def shutdown(ctx: dict) -> None:
    await broadcaster.stop()


async def run_ocr(
    ctx: dict,
    image_uuid: str,
    min_confidence: float,
    job_id: str,
    lang: str,
) -> int:
    try:
        return await ocr_service.run_ocr_job_detached(
            image_uuid=UUID(image_uuid),
            min_confidence=min_confidence,
            job_id=UUID(job_id),
            lang=lang,
        )
    except Exception as exc:
        logger.exception("OCR job %s failed for image %s", job_id, image_uuid)
        await broadcaster.publish(
            Event(
                type="ocr_failed",
                data={"image_id": image_uuid, "job_id": job_id, "error": str(exc)},
            )
        )
        raise
    finally:
        await broadcaster.publish(
            Event(
                type="ocr_finished",
                data={"image_id": image_uuid, "job_id": job_id},
            )
        )


def _redis_settings() -> RedisSettings:
    return RedisSettings.from_dsn(settings.REDIS_URL)


class WorkerSettings:
    functions = [run_ocr]
    on_startup = startup
    on_shutdown = shutdown
    redis_settings = _redis_settings()
    max_jobs = settings.OCR_WORKER_CONCURRENCY
    job_timeout = 600
    keep_result = 0
