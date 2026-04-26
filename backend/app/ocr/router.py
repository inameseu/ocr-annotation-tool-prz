import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.auth.dependencies import get_current_user
from app.images.dependencies import valid_image
from app.images.schemas import ImageOut
from app.ocr.config import ocr_settings
from app.ocr.queue import get_pool
from app.ocr.schemas import OcrJobOut, OcrTrigger

router = APIRouter(tags=["ocr"], dependencies=[Depends(get_current_user)])

ImageDep = Annotated[ImageOut, Depends(valid_image)]


@router.post(
    "/images/{image_id}/ocr",
    response_model=OcrJobOut,
    status_code=status.HTTP_202_ACCEPTED,
)
async def trigger_ocr(
    image: ImageDep,
    body: OcrTrigger = OcrTrigger(),
):
    job_id = uuid.uuid4()
    min_conf = body.min_confidence if body.min_confidence is not None else ocr_settings.OCR_MIN_CONFIDENCE

    pool = get_pool()
    await pool.enqueue_job(
        "run_ocr",
        str(image.uuid),
        min_conf,
        str(job_id),
        ocr_settings.OCR_LANG,
    )

    return OcrJobOut(job_id=job_id, status="queued", image_id=image.uuid)
