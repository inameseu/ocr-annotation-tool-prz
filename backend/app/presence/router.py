from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.auth.dependencies import get_current_user
from app.auth.models import User
from app.presence import service
from app.presence.schemas import HeartbeatIn, PresenceMap

router = APIRouter(
    prefix="/presence",
    tags=["presence"],
    dependencies=[Depends(get_current_user)],
)

CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("/heartbeat", status_code=status.HTTP_204_NO_CONTENT)
async def heartbeat(body: HeartbeatIn, user: CurrentUser) -> None:
    await service.heartbeat(user=user, image_uuid=body.image_uuid)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def clear(user: CurrentUser) -> None:
    await service.clear(user=user)


@router.get("", response_model=PresenceMap)
async def list_presence() -> PresenceMap:
    by_image = await service.list_all()
    return PresenceMap(by_image=by_image)
