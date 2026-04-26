import uuid

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.exceptions import Unauthorized
from app.auth.models import User
from app.auth.service import get_user_by_uuid
from app.auth.utils import decode_jwt
from app.database import get_session


async def get_current_user(
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> User:
    token = request.cookies.get("access_token")
    if not token:
        raise Unauthorized()

    payload = decode_jwt(token)  # raises InvalidToken on failure
    try:
        user_uuid = uuid.UUID(payload["sub"])
    except (KeyError, ValueError):
        raise Unauthorized()

    user = await get_user_by_uuid(user_uuid, session)
    if user is None:
        raise Unauthorized()

    return user


async def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise Unauthorized()
    return user
