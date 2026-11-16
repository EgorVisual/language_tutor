from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from ai_language_tutor.domain.story.model import (
    STORY_SIZES,
    TEMPERATURE_KEY,
    DEFAULT_SIZE_SPECS,
    DEFAULT_WORD_QUOTAS,
    VALIDATION_ATTEMPTS_KEY,
    DEFAULT_STORY_TEMPERATURE,
    DEFAULT_VALIDATION_ATTEMPTS,
    StoryGenerationConfig,
    StoryGenerationSettings,
    size_spec_key,
    word_quota_key,
)


class StoryGenerationSettingsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_settings(self) -> StoryGenerationConfig:
        rows = (await self._session.execute(select(StoryGenerationSettings))).scalars().all()
        raw = {row.key: row.value for row in rows}
        return StoryGenerationConfig(
            validation_attempts=_int_or(raw.get(VALIDATION_ATTEMPTS_KEY), DEFAULT_VALIDATION_ATTEMPTS),
            temperature=_float_or(raw.get(TEMPERATURE_KEY), DEFAULT_STORY_TEMPERATURE),
            word_quotas={
                size: _int_or(raw.get(word_quota_key(size)), DEFAULT_WORD_QUOTAS[size]) for size in STORY_SIZES
            },
            size_specs={size: _size_spec(raw, size) for size in STORY_SIZES},
        )


def _int_or(value: str | None, default: int) -> int:
    if value is None:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def _float_or(value: str | None, default: float) -> float:
    if value is None:
        return default
    try:
        return float(value)
    except ValueError:
        return default


def _size_spec(raw: dict[str, str], size: str) -> tuple[int, int, int, int]:
    default = DEFAULT_SIZE_SPECS[size]
    return (
        _int_or(raw.get(size_spec_key(size, "min_words")), default[0]),
        _int_or(raw.get(size_spec_key(size, "max_words")), default[1]),
        _int_or(raw.get(size_spec_key(size, "sentences_min")), default[2]),
        _int_or(raw.get(size_spec_key(size, "sentences_max")), default[3]),
    )
