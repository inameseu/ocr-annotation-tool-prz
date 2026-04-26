import json
import uuid as _uuid

from redis.asyncio import Redis

from app.auth.models import User
from app.events.broadcaster import Event, broadcaster
from app.presence.schemas import PresenceUser

PRESENCE_TTL = 30
_ALL_PATTERN = "presence:image:*:user:*"

_redis: Redis | None = None


async def start(redis_url: str) -> None:
    global _redis
    _redis = Redis.from_url(redis_url, decode_responses=True)


async def stop() -> None:
    global _redis
    if _redis is not None:
        await _redis.aclose()
        _redis = None


def _client() -> Redis:
    if _redis is None:
        raise RuntimeError("presence service not started")
    return _redis


def _image_user_key(image_uuid: _uuid.UUID, user_uuid: _uuid.UUID) -> str:
    return f"presence:image:{image_uuid}:user:{user_uuid}"


def _user_index_key(user_uuid: _uuid.UUID) -> str:
    return f"presence:user:{user_uuid}"


def _image_pattern(image_uuid: _uuid.UUID) -> str:
    return f"presence:image:{image_uuid}:user:*"


async def _occupants(image_uuid: _uuid.UUID) -> list[PresenceUser]:
    redis = _client()
    occupants: list[PresenceUser] = []
    async for key in redis.scan_iter(match=_image_pattern(image_uuid)):
        raw = await redis.get(key)
        if raw is None:
            continue
        try:
            occupants.append(PresenceUser(**json.loads(raw)))
        except (json.JSONDecodeError, ValueError, TypeError):
            continue
    return occupants


async def _broadcast(image_uuid: _uuid.UUID) -> None:
    occupants = await _occupants(image_uuid)
    await broadcaster.publish(
        Event(
            type="presence_changed",
            data={
                "image_id": str(image_uuid),
                "users": [u.model_dump(mode="json") for u in occupants],
            },
        )
    )


async def heartbeat(*, user: User, image_uuid: _uuid.UUID) -> None:
    redis = _client()
    info = json.dumps(
        {
            "user_uuid": str(user.uuid),
            "name": user.name,
            "email": user.email,
        }
    )

    prev_image_uuid: _uuid.UUID | None = None
    prev_raw = await redis.get(_user_index_key(user.uuid))
    if prev_raw and prev_raw != str(image_uuid):
        try:
            prev_image_uuid = _uuid.UUID(prev_raw)
        except ValueError:
            prev_image_uuid = None
        if prev_image_uuid is not None:
            await redis.delete(_image_user_key(prev_image_uuid, user.uuid))

    await redis.set(_image_user_key(image_uuid, user.uuid), info, ex=PRESENCE_TTL)
    await redis.set(_user_index_key(user.uuid), str(image_uuid), ex=PRESENCE_TTL)

    if prev_image_uuid is not None:
        await _broadcast(prev_image_uuid)
    await _broadcast(image_uuid)


async def clear(*, user: User) -> None:
    redis = _client()
    prev_raw = await redis.get(_user_index_key(user.uuid))
    if not prev_raw:
        return
    try:
        prev_image_uuid = _uuid.UUID(prev_raw)
    except ValueError:
        await redis.delete(_user_index_key(user.uuid))
        return
    await redis.delete(_image_user_key(prev_image_uuid, user.uuid))
    await redis.delete(_user_index_key(user.uuid))
    await _broadcast(prev_image_uuid)


async def list_all() -> dict[str, list[PresenceUser]]:
    redis = _client()
    by_image: dict[str, list[PresenceUser]] = {}
    async for key in redis.scan_iter(match=_ALL_PATTERN):
        raw = await redis.get(key)
        if raw is None:
            continue
        parts = key.split(":")
        if len(parts) != 5:
            continue
        image_id = parts[2]
        try:
            by_image.setdefault(image_id, []).append(PresenceUser(**json.loads(raw)))
        except (json.JSONDecodeError, ValueError, TypeError):
            continue
    return by_image
