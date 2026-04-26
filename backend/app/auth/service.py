import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.models import AuthToken, User
from app.auth.exceptions import InvalidToken
from app.auth.utils import generate_magic_token, send_magic_link_email


async def request_magic_link(email: str, session: AsyncSession) -> None:
    result = await session.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    if user is None:
        user = User(email=email)
        session.add(user)
        await session.flush()

    token = AuthToken(
        user_id=user.uuid,
        token=generate_magic_token(),
        expires_at=datetime.now(tz=timezone.utc) + timedelta(minutes=15),
    )
    session.add(token)
    await session.commit()

    send_magic_link_email(email, token.token)


async def verify_magic_token(raw_token: str, session: AsyncSession) -> User:
    result = await session.execute(
        select(AuthToken).where(AuthToken.token == raw_token)
    )
    token = result.scalar_one_or_none()

    now = datetime.now(tz=timezone.utc)
    if (
        token is None
        or token.used
        or token.expires_at.replace(tzinfo=timezone.utc) < now
    ):
        raise InvalidToken()

    token.used = True

    user_result = await session.execute(select(User).where(User.uuid == token.user_id))
    user = user_result.scalar_one()
    user.last_login = now

    await session.commit()
    return user


async def get_user_by_uuid(user_uuid: uuid.UUID, session: AsyncSession) -> User | None:
    result = await session.execute(select(User).where(User.uuid == user_uuid))
    return result.scalar_one_or_none()
