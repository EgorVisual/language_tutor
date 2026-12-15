import json
from typing import Protocol

from redis.asyncio import Redis
from redis.exceptions import RedisError


class Cache(Protocol):
    async def get_json(self, key: str) -> dict | None: ...

    async def set_json(self, key: str, value: dict, ttl: int) -> None: ...

    async def get_text(self, key: str) -> str | None: ...

    async def set_text(self, key: str, value: str, ttl: int) -> None: ...


class RedisCache:
    def __init__(self, client: Redis) -> None:
        self._client = client

    async def get_json(self, key: str) -> dict | None:
        raw = await self._get(key)
        if raw is None:
            return None
        try:
            parsed = json.loads(raw)
        except (TypeError, ValueError):
            return None
        return parsed if isinstance(parsed, dict) else None

    async def set_json(self, key: str, value: dict, ttl: int) -> None:
        await self._set(key, json.dumps(value), ttl)

    async def get_text(self, key: str) -> str | None:
        return await self._get(key)

    async def set_text(self, key: str, value: str, ttl: int) -> None:
        await self._set(key, value, ttl)

    async def _get(self, key: str) -> str | None:
        try:
            raw = await self._client.get(key)
        except (RedisError, TimeoutError):
            return None
        return raw.decode("utf-8") if raw is not None else None

    async def _set(self, key: str, value: str, ttl: int) -> None:
        try:
            await self._client.set(key, value, ex=ttl)
        except (RedisError, TimeoutError):
            return


class NullCache:
    async def get_json(self, key: str) -> dict | None:
        return None

    async def set_json(self, key: str, value: dict, ttl: int) -> None:
        return None

    async def get_text(self, key: str) -> str | None:
        return None

    async def set_text(self, key: str, value: str, ttl: int) -> None:
        return None
