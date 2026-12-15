import json
from unittest.mock import AsyncMock

from core.cache import NullCache, RedisCache
from redis.exceptions import ConnectionError as RedisConnectionError


async def test_null_cache_returns_none_for_reads() -> None:
    cache = NullCache()

    assert await cache.get_json("k") is None
    assert await cache.get_text("k") is None


async def test_null_cache_writes_are_noop() -> None:
    cache = NullCache()

    await cache.set_json("k", {"a": 1}, 10)
    await cache.set_text("k", "v", 10)


async def test_redis_cache_get_json_roundtrip() -> None:
    client = AsyncMock()
    client.get.return_value = b'{"verdict": "correct"}'
    cache = RedisCache(client)

    result = await cache.get_json("k")

    assert result == {"verdict": "correct"}
    client.get.assert_awaited_once_with("k")


async def test_redis_cache_set_json_serializes_with_ttl() -> None:
    client = AsyncMock()
    cache = RedisCache(client)

    await cache.set_json("k", {"a": 1}, 30)

    client.set.assert_awaited_once_with("k", json.dumps({"a": 1}), ex=30)


async def test_redis_cache_get_text_roundtrip() -> None:
    client = AsyncMock()
    client.get.return_value = b"hello"
    cache = RedisCache(client)

    assert await cache.get_text("k") == "hello"


async def test_redis_cache_set_text_with_ttl() -> None:
    client = AsyncMock()
    cache = RedisCache(client)

    await cache.set_text("k", "hello", 60)

    client.set.assert_awaited_once_with("k", "hello", ex=60)


async def test_redis_cache_get_degrades_to_miss_on_error() -> None:
    client = AsyncMock()
    client.get.side_effect = RedisConnectionError("down")
    cache = RedisCache(client)

    assert await cache.get_json("k") is None
    assert await cache.get_text("k") is None


async def test_redis_cache_set_swallows_errors() -> None:
    client = AsyncMock()
    client.set.side_effect = RedisConnectionError("down")
    cache = RedisCache(client)

    await cache.set_json("k", {"a": 1}, 10)
    await cache.set_text("k", "v", 10)
