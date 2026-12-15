import json


class DictCache:
    """In-memory Cache implementation for tests."""

    def __init__(self) -> None:
        self._data: dict[str, str] = {}

    async def get_json(self, key: str) -> dict | None:
        raw = self._data.get(key)
        if raw is None:
            return None
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else None

    async def set_json(self, key: str, value: dict, ttl: int) -> None:
        self._data[key] = json.dumps(value)

    async def get_text(self, key: str) -> str | None:
        return self._data.get(key)

    async def set_text(self, key: str, value: str, ttl: int) -> None:
        self._data[key] = value
