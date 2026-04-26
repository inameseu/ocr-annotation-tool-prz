from uuid import UUID

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.images import service
from app.images.exceptions import ImageNotFound
from app.images.schemas import ImageOut


async def valid_image(
    image_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> ImageOut:
    image = await service.get_image_by_uuid(session, image_id)
    if not image:
        raise ImageNotFound()
    return image
