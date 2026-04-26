from uuid import UUID

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.annotations import service
from app.annotations.exceptions import AnnotationNotFound
from app.annotations.schemas import AnnotationOut
from app.database import get_session


async def valid_annotation(
    annotation_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> AnnotationOut:
    annotation = await service.get_annotation_by_uuid(session, annotation_id)
    if not annotation:
        raise AnnotationNotFound()
    return annotation
