from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.annotations.constants import AnnotationSource, AnnotationStatus
from app.annotations.exceptions import AnnotationNotFound
from app.annotations.models import Annotation
from app.annotations.schemas import AnnotationCreate, AnnotationOut, AnnotationUpdate


async def list_annotations(
    session: AsyncSession,
    *,
    image_uuid: UUID,
    status: AnnotationStatus | None = None,
    source: AnnotationSource | None = None,
) -> list[AnnotationOut]:
    query = select(Annotation).where(Annotation.image_uuid == image_uuid)
    if status:
        query = query.where(Annotation.status == status)
    if source:
        query = query.where(Annotation.source == source)
    query = query.order_by(Annotation.id.asc())
    result = await session.execute(query)
    return [AnnotationOut.model_validate(a) for a in result.scalars().all()]


async def create_annotation(
    session: AsyncSession,
    *,
    image_uuid: UUID,
    data: AnnotationCreate,
) -> AnnotationOut:
    annotation = Annotation(
        image_uuid=image_uuid,
        type=data.type,
        label=data.label,
        points=[p.model_dump() for p in data.points],
        source=data.source,
        status=AnnotationStatus.PENDING,
    )
    session.add(annotation)
    await session.commit()
    await session.refresh(annotation)
    return AnnotationOut.model_validate(annotation)


async def update_annotation(
    session: AsyncSession,
    *,
    annotation: AnnotationOut,
    data: AnnotationUpdate,
) -> AnnotationOut:
    result = await session.execute(select(Annotation).where(Annotation.uuid == annotation.uuid))
    db_ann = result.scalar_one_or_none()
    if not db_ann:
        raise AnnotationNotFound()

    if data.label is not None:
        db_ann.label = data.label
    if data.points is not None:
        db_ann.points = [p.model_dump() for p in data.points]
        if db_ann.source == AnnotationSource.OCR:
            db_ann.status = AnnotationStatus.ACCEPTED

    await session.commit()
    await session.refresh(db_ann)
    return AnnotationOut.model_validate(db_ann)


async def delete_annotation(session: AsyncSession, *, annotation: AnnotationOut) -> None:
    result = await session.execute(select(Annotation).where(Annotation.uuid == annotation.uuid))
    db_ann = result.scalar_one_or_none()
    if not db_ann:
        raise AnnotationNotFound()
    await session.delete(db_ann)
    await session.commit()


async def update_annotation_status(
    session: AsyncSession,
    *,
    annotation: AnnotationOut,
    status: AnnotationStatus,
) -> AnnotationOut:
    result = await session.execute(select(Annotation).where(Annotation.uuid == annotation.uuid))
    db_ann = result.scalar_one_or_none()
    if not db_ann:
        raise AnnotationNotFound()
    db_ann.status = status
    await session.commit()
    await session.refresh(db_ann)
    return AnnotationOut.model_validate(db_ann)


async def get_annotation_by_uuid(session: AsyncSession, annotation_uuid: UUID) -> AnnotationOut | None:
    result = await session.execute(select(Annotation).where(Annotation.uuid == annotation_uuid))
    db_ann = result.scalar_one_or_none()
    if not db_ann:
        return None
    return AnnotationOut.model_validate(db_ann)
