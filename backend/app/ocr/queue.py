from arq import create_pool
from arq.connections import ArqRedis, RedisSettings

from app.config import settings

_pool: ArqRedis | None = None


async def start_pool() -> None:
    global _pool
    _pool = await create_pool(RedisSettings.from_dsn(settings.REDIS_URL))


async def stop_pool() -> None:
    global _pool
    if _pool is not None:
        await _pool.aclose()
        _pool = None


def get_pool() -> ArqRedis:
    if _pool is None:
        raise RuntimeError("arq pool not started — call start_pool() in lifespan")
    return _pool
