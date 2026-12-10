from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from ai_language_tutor.domain.ai_economy.model import AiSetting
from ai_language_tutor.domain.repositories.ai_economy_repository import AiEconomyRepository


async def test_increment_daily_count_is_cumulative(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        repo = AiEconomyRepository(session)
        assert await repo.increment_daily_count("u1") == 1
        assert await repo.increment_daily_count("u1") == 2
        assert await repo.increment_daily_count("u1") == 3
        assert await repo.get_daily_count("u1") == 3
        assert await repo.get_daily_count("u2") == 0


async def test_cache_roundtrip(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        repo = AiEconomyRepository(session)
        assert await repo.get_cache("k1") is None
        await repo.set_cache("k1", {"verdict": "correct", "hint": "hi"})
        assert await repo.get_cache("k1") == {"verdict": "correct", "hint": "hi"}
        await repo.set_cache("k1", {"verdict": "incorrect", "hint": "no"})
        assert await repo.get_cache("k1") == {"verdict": "incorrect", "hint": "no"}


async def test_get_settings_defaults(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        repo = AiEconomyRepository(session)
        settings = await repo.get_settings()
        assert settings.sentence_grading_enabled is True
        assert settings.sentence_grading_daily_limit == 50
        assert settings.sentence_grading_session_limit == 25


async def test_get_settings_reads_seeded_values(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        session.add(AiSetting(key="sentence_grading_enabled", value="0"))
        session.add(AiSetting(key="sentence_grading_daily_limit", value="7"))
        session.add(AiSetting(key="sentence_grading_session_limit", value="3"))
        await session.commit()
        repo = AiEconomyRepository(session)
        settings = await repo.get_settings()
        assert settings.sentence_grading_enabled is False
        assert settings.sentence_grading_daily_limit == 7
        assert settings.sentence_grading_session_limit == 3
