from redis.asyncio import Redis

from app.config import settings


def create_redis_client() -> Redis:
    return Redis.from_url(
        settings.REDIS_URL,
        decode_responses=False,
        socket_connect_timeout=2.0,
        socket_timeout=2.0,
    )
