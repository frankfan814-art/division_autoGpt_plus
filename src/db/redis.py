"""Redis 连接池。"""

from redis.asyncio import Redis

from src.config import settings

_redis: Redis | None = None


async def init_redis() -> None:
    global _redis
    _redis = Redis.from_url(settings.REDIS_URL, decode_responses=True)


async def get_redis() -> Redis:
    if _redis is None:
        await init_redis()
    if _redis is None:
        raise RuntimeError("Redis is not initialized")
    return _redis


async def close_redis() -> None:
    if _redis is not None:
        await _redis.close()
