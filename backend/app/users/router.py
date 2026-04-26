import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_admin
from app.auth.models import User
from app.auth.schemas import UserOut
from app.database import get_session
from app.pagination import PaginationParams, pagination
from app.users.schemas import UserListOut, UserUpdate
from app.users.service import delete_user, list_users, update_user

router = APIRouter(tags=["users"])


@router.get("/users", response_model=UserListOut)
async def get_users(
    params: PaginationParams = Depends(pagination),
    session: AsyncSession = Depends(get_session),
    _admin: User = Depends(require_admin),
) -> UserListOut:
    items, total = await list_users(session, params.offset, params.limit)
    return UserListOut(items=items, total=total)


@router.patch("/users/{user_uuid}", response_model=UserOut)
async def patch_user(
    user_uuid: uuid.UUID,
    body: UserUpdate,
    session: AsyncSession = Depends(get_session),
    _admin: User = Depends(require_admin),
) -> User:
    return await update_user(user_uuid, body, session)


@router.delete("/users/{user_uuid}", status_code=204)
async def remove_user(
    user_uuid: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    _admin: User = Depends(require_admin),
) -> None:
    await delete_user(user_uuid, session)
