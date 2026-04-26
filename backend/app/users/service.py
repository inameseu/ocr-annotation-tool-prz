import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import User
from app.users.schemas import UserUpdate


async def list_users(session: AsyncSession, offset: int, limit: int) -> tuple[list[User], int]:
    count_result = await session.execute(select(func.count()).select_from(User))
    total = count_result.scalar_one()

    result = await session.execute(select(User).offset(offset).limit(limit))
    return result.scalars().all(), total


async def update_user(user_uuid: uuid.UUID, data: UserUpdate, session: AsyncSession) -> User:
    result = await session.execute(select(User).where(User.uuid == user_uuid))
    user = result.scalar_one_or_none()

    if user is None:
        from app.users.exceptions import UserNotFound
        raise UserNotFound()

    if data.name is not None:
        user.name = data.name
    if data.role is not None:
        user.role = data.role

    await session.commit()
    return user


async def delete_user(user_uuid: uuid.UUID, session: AsyncSession) -> None:
    result = await session.execute(select(User).where(User.uuid == user_uuid))
    user = result.scalar_one_or_none()

    if user is None:
        from app.users.exceptions import UserNotFound
        raise UserNotFound()

    await session.delete(user)
    await session.commit()
