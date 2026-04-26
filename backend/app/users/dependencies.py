import uuid

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import User
from app.database import get_session
from app.users.exceptions import UserNotFound


async def valid_user(
    user_uuid: uuid.UUID,
    session: AsyncSession = Depends(get_session),
) -> User:
    result = await session.execute(select(User).where(User.uuid == user_uuid))
    user = result.scalar_one_or_none()
    if user is None:
        raise UserNotFound()
    return user
