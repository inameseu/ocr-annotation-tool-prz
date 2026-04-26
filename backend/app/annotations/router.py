from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.annotations import service
from app.annotations.constants import AnnotationSource, AnnotationStatus
from app.annotations.dependencies import valid_annotation
from app.annotations.schemas import (
    AnnotationCreate,
    AnnotationOut,
    AnnotationUpdate,
)
from app.auth.dependencies import get_current_user
from app.database import get_session
from app.images.dependencies import valid_image
from app.images.schemas import ImageOut

router = APIRouter(tags=["annotations"], dependencies=[Depends(get_current_user)])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
ImageDep = Annotated[ImageOut, Depends(valid_image)]
AnnotationDep = Annotated[AnnotationOut, Depends(valid_annotation)]


@router.get("/images/{image_id}/annotations", response_model=list[AnnotationOut])
async def list_annotations(
    image: ImageDep,
    session: SessionDep,
    annotation_status: Annotated[AnnotationStatus | None, Query(alias="status")] = None,
    source: Annotated[AnnotationSource | None, Query()] = None,
):
    return await service.list_annotations(
        session, image_uuid=image.uuid, status=annotation_status, source=source
    )


@router.post(
    "/images/{image_id}/annotations",
    response_model=AnnotationOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_annotation(
    body: AnnotationCreate,
    image: ImageDep,
    session: SessionDep,
):
    return await service.create_annotation(session, image_uuid=image.uuid, data=body)


@router.patch("/annotations/{annotation_id}", response_model=AnnotationOut)
async def update_annotation(
    body: AnnotationUpdate,
    annotation: AnnotationDep,
    session: SessionDep,
):
    return await service.update_annotation(session, annotation=annotation, data=body)


@router.delete("/annotations/{annotation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_annotation(annotation: AnnotationDep, session: SessionDep):
    await service.delete_annotation(session, annotation=annotation)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/annotations/{annotation_id}/accept", response_model=AnnotationOut)
async def accept_annotation(annotation: AnnotationDep, session: SessionDep):
    return await service.update_annotation_status(
        session, annotation=annotation, status=AnnotationStatus.ACCEPTED
    )
