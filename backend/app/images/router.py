from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, File, Query, Response, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.database import get_session
from app.exceptions import ErrorDetail
from app.images import service
from app.images.constants import ImageStatus
from app.images.dependencies import valid_image
from app.images.schemas import ImageListOut, ImageOut
from app.pagination import PaginationParams, pagination

router = APIRouter(prefix="/images", tags=["images"], dependencies=[Depends(get_current_user)])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
ImageDep = Annotated[ImageOut, Depends(valid_image)]
PaginationDep = Annotated[PaginationParams, Depends(pagination)]

IMMUTABLE_CACHE = "public, max-age=31536000, immutable"


@router.get("", response_model=ImageListOut)
async def list_images(
    session: SessionDep,
    pag: PaginationDep,
    image_status: Annotated[ImageStatus | None, Query(alias="status")] = None,
):
    return await service.list_images(session, status=image_status, limit=pag.limit, offset=pag.offset)


@router.post(
    "",
    response_model=ImageOut,
    status_code=status.HTTP_201_CREATED,
    responses={status.HTTP_409_CONFLICT: {"model": ErrorDetail, "description": "Image already exists"}},
)
async def upload_image(
    session: SessionDep,
    background_tasks: BackgroundTasks,
    file: Annotated[UploadFile, File(description="Image file to upload")],
):
    return await service.create_image(session, file=file, background_tasks=background_tasks)


@router.post(
    "/bulk",
    response_model=list[ImageOut],
    status_code=status.HTTP_201_CREATED,
)
async def bulk_upload_images(
    session: SessionDep,
    background_tasks: BackgroundTasks,
    file: Annotated[UploadFile, File(description="ZIP archive containing images")],
):
    return await service.bulk_create_images(session, file=file, background_tasks=background_tasks)


@router.get("/{image_id}", response_model=ImageOut)
async def get_image(image: ImageDep):
    return image


@router.get("/{image_id}/file")
async def serve_image_file(image: ImageDep, session: SessionDep, response: Response):
    response.headers["Cache-Control"] = IMMUTABLE_CACHE
    return await service.get_image_file_response(session, image=image)


@router.get("/{image_id}/thumb")
async def serve_image_thumb(image: ImageDep, session: SessionDep, response: Response):
    response.headers["Cache-Control"] = IMMUTABLE_CACHE
    return await service.get_image_thumb_response(session, image=image)
