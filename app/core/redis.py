from core.config import SETTINGS
from redis.asyncio import Redis


_client: Redis | None = None


def get_redis_client() -> Redis | None:
    global _client

    url = SETTINGS.REDIS.URL
    if not url:
        return None
    if _client is None:
        _client = Redis.from_url(url, socket_connect_timeout=1, socket_timeout=1)
    return _client


async def close_redis_client() -> None:
    global _client

    if _client is not None:
        await _client.aclose()
        _client = None
