from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from ai_language_tutor.domain.ai_economy.model import (
    SENTENCE_GRADING_ENABLED_KEY,
    DEFAULT_SENTENCE_GRADING_ENABLED,
    SENTENCE_GRADING_DAILY_LIMIT_KEY,
    SENTENCE_GRADING_SESSION_LIMIT_KEY,
    DEFAULT_SENTENCE_GRADING_DAILY_LIMIT,
    DEFAULT_SENTENCE_GRADING_SESSION_LIMIT,
    AiUsage,
    AiSetting,
    AiEconomyConfig,
    LlmResponseCache,
)


def _int_or(value: str | None, default: int) -> int:
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def _bool_or(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class AiEconomyRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_settings(self) -> AiEconomyConfig:
        rows = (await self._session.execute(select(AiSetting))).scalars().all()
        raw = {row.key: row.value for row in rows}
        return AiEconomyConfig(
            sentence_grading_enabled=_bool_or(raw.get(SENTENCE_GRADING_ENABLED_KEY), DEFAULT_SENTENCE_GRADING_ENABLED),
            sentence_grading_daily_limit=_int_or(
                raw.get(SENTENCE_GRADING_DAILY_LIMIT_KEY), DEFAULT_SENTENCE_GRADING_DAILY_LIMIT
            ),
            sentence_grading_session_limit=_int_or(
                raw.get(SENTENCE_GRADING_SESSION_LIMIT_KEY), DEFAULT_SENTENCE_GRADING_SESSION_LIMIT
            ),
        )

    async def get_daily_count(self, user_id: str) -> int:
        today = datetime.now(timezone.utc).date()
        row = (
            await self._session.execute(select(AiUsage).where(AiUsage.user_id == user_id, AiUsage.date == today))
        ).scalar_one_or_none()
        return row.call_count if row is not None else 0

    async def increment_daily_count(self, user_id: str) -> int:
        today = datetime.now(timezone.utc).date()
        dialect_name = self._session.get_bind().dialect.name
        if dialect_name == "sqlite":
            from sqlalchemy.dialects.sqlite import insert as dialect_insert
        else:
            from sqlalchemy.dialects.postgresql import insert as dialect_insert  # type: ignore[assignment]

        statement = dialect_insert(AiUsage).values(user_id=user_id, date=today, call_count=1)
        statement = statement.on_conflict_do_update(
            index_elements=["user_id", "date"],
            set_={"call_count": AiUsage.call_count + 1},
        )
        await self._session.execute(statement)
        await self._session.commit()
        return await self.get_daily_count(user_id)

    async def get_cache(self, cache_key: str) -> dict | None:
        row = (
            await self._session.execute(select(LlmResponseCache).where(LlmResponseCache.cache_key == cache_key))
        ).scalar_one_or_none()
        return dict(row.payload) if row is not None else None

    async def set_cache(self, cache_key: str, payload: dict) -> None:
        existing = (
            await self._session.execute(select(LlmResponseCache).where(LlmResponseCache.cache_key == cache_key))
        ).scalar_one_or_none()
        if existing is not None:
            existing.payload = payload
        else:
            self._session.add(LlmResponseCache(cache_key=cache_key, payload=payload))
        await self._session.commit()
