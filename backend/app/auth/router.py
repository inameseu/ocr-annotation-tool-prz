from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.auth.models import User
from app.auth.schemas import MagicLinkRequest, MessageResponse, UserOut, VerifyTokenRequest
from app.auth.service import request_magic_link, verify_magic_token
from app.auth.utils import create_jwt
from app.config import settings
from app.database import get_session

router = APIRouter(tags=["auth"])


@router.post("/auth/magic-link", response_model=MessageResponse)
async def magic_link(
    body: MagicLinkRequest,
    session: AsyncSession = Depends(get_session),
) -> MessageResponse:
    await request_magic_link(body.email, session)
    return MessageResponse(message="Check your email for a login link")


@router.post("/auth/verify", response_model=MessageResponse)
async def verify(
    body: VerifyTokenRequest,
    response: Response,
    session: AsyncSession = Depends(get_session),
) -> MessageResponse:
    user = await verify_magic_token(body.token, session)
    jwt_token = create_jwt(str(user.uuid))
    response.set_cookie(
        key="access_token",
        value=jwt_token,
        httponly=True,
        samesite="lax",
        secure=settings.ENVIRONMENT != "local",
        max_age=settings.JWT_EXP_MINUTES * 60,
    )
    return MessageResponse(message="Logged in")


@router.post("/auth/logout", response_model=MessageResponse)
async def logout(response: Response) -> MessageResponse:
    response.delete_cookie(key="access_token")
    return MessageResponse(message="Logged out")


@router.get("/auth/me", response_model=UserOut)
async def me(current_user: User = Depends(get_current_user)) -> User:
    return current_user
