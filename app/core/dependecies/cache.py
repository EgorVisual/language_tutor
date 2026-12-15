from core.cache import Cache, NullCache, RedisCache
from core.redis import get_redis_client


def get_cache() -> Cache:
    client = get_redis_client()
    if client is None:
        return NullCache()
    return RedisCache(client)
