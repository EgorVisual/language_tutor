from datetime import datetime, timezone
from unittest.mock import AsyncMock

from core.cache import Cache
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from ai_language_tutor.domain.card import Card
from ai_language_tutor.domain.deck import Deck
from ai_language_tutor.domain.user import User
from ai_language_tutor.domain.ai_economy.model import AiUsage, AiSetting
from ai_language_tutor.services.exercises.service import ExerciseSessionService
from ai_language_tutor.services.gamification.service import GamificationService
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository
from ai_language_tutor.domain.repositories.ai_economy_repository import AiEconomyRepository
from ai_language_tutor.services.exercises.sentence_grading.service import SentenceGrade, SentenceGradingError

from tests.cache_stub import DictCache


async def _create_user(session: AsyncSession, user_id: str = "u1") -> None:
    session.add(User(id=user_id, email=f"{user_id}@example.com", password_hash="x"))  # noqa: S106
    await session.commit()


async def _create_deck(session: AsyncSession, user_id: str = "u1") -> int:
    result = await session.execute(Deck.__table__.insert().values(name="D", user_id=user_id))
    await session.commit()
    return int(result.inserted_primary_key[0])


async def _add_card(session: AsyncSession, deck_id: int, front: str = "apple") -> int:
    result = await session.execute(
        Card.__table__.insert().values(
            front=front,
            back="яблоко",
            deck_id=deck_id,
            translations={"ru": "яблоко"},
            review_count=1,
        )
    )
    await session.commit()
    return int(result.inserted_primary_key[0])


def _service(session: AsyncSession, grading: AsyncMock, cache: Cache | None = None) -> ExerciseSessionService:
    return ExerciseSessionService(
        card_repository=CardRepository(session),
        deck_repository=DeckRepository(session),
        gamification_service=GamificationService(session),
        sentence_grading_service=grading,
        ai_economy_repository=AiEconomyRepository(session),
        cache=cache,
    )


def _grading(
    verdict: str = "correct",
    hint: str = "Great!",
    errors: tuple[str, ...] = (),
    rule: str = "",
    corrected_sentence: str = "",
    natural_variant: str | None = None,
) -> AsyncMock:
    grading = AsyncMock()
    grading.grade.return_value = SentenceGrade(
        verdict=verdict,
        hint=hint,
        errors=errors,
        rule=rule,
        corrected_sentence=corrected_sentence,
        natural_variant=natural_variant,
    )
    return grading


async def test_check_sentence_returns_verdict_and_hint(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        card_id = await _add_card(session, deck_id)
        service = _service(session, _grading("correct", "Well done!"))

        result = await service.check_answer("u1", deck_id, f"sentence_composition:{card_id}", "I ate an apple.", "ru")

        assert result is not None
        assert result["correct"] is True
        assert result["verdict"] == "correct"
        assert result["hint"] == "Well done!"


async def test_check_sentence_partial_is_completed(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        card_id = await _add_card(session, deck_id)
        service = _service(session, _grading("partial", "Almost!"))

        result = await service.check_answer("u1", deck_id, f"sentence_composition:{card_id}", "I eated an apple.", "ru")

        assert result is not None
        assert result["correct"] is True
        assert result["verdict"] == "partial"


async def test_check_sentence_incorrect_is_not_completed(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        card_id = await _add_card(session, deck_id)
        service = _service(session, _grading("incorrect", "Wrong usage."))

        result = await service.check_answer("u1", deck_id, f"sentence_composition:{card_id}", "I like dogs.", "ru")

        assert result is not None
        assert result["correct"] is False
        assert result["verdict"] == "incorrect"


async def test_check_sentence_unavailable_when_flag_off(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        card_id = await _add_card(session, deck_id)
        session.add(AiSetting(key="sentence_grading_enabled", value="0"))
        await session.commit()
        service = _service(session, _grading())

        result = await service.check_answer("u1", deck_id, f"sentence_composition:{card_id}", "I ate an apple.", "ru")

        assert result == {"error": "unavailable"}


async def test_check_sentence_unavailable_when_daily_limit_reached(
    session_maker: async_sessionmaker[AsyncSession],
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        card_id = await _add_card(session, deck_id)
        session.add(AiSetting(key="sentence_grading_daily_limit", value="1"))
        session.add(AiUsage(user_id="u1", date=datetime.now(timezone.utc).date(), call_count=1))
        await session.commit()
        service = _service(session, _grading())

        result = await service.check_answer("u1", deck_id, f"sentence_composition:{card_id}", "I ate an apple.", "ru")

        assert result == {"error": "unavailable"}


async def test_check_sentence_uses_cache_on_repeat(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        card_id = await _add_card(session, deck_id)
        grading = _grading("correct", "Great!")
        service = _service(session, grading, cache=DictCache())

        first = await service.check_answer("u1", deck_id, f"sentence_composition:{card_id}", "I ate an apple.", "ru")
        second = await service.check_answer("u1", deck_id, f"sentence_composition:{card_id}", "I ate an apple.", "ru")

        assert first["verdict"] == "correct"
        assert second["verdict"] == "correct"
        assert grading.grade.await_count == 1


async def test_check_sentence_llm_failure(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        card_id = await _add_card(session, deck_id)
        grading = AsyncMock()
        grading.grade.side_effect = SentenceGradingError("boom")
        service = _service(session, grading)

        result = await service.check_answer("u1", deck_id, f"sentence_composition:{card_id}", "I ate an apple.", "ru")

        assert result == {"error": "llm_failed"}


async def test_check_sentence_returns_extended_feedback(
    session_maker: async_sessionmaker[AsyncSession],
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        card_id = await _add_card(session, deck_id)
        service = _service(
            session,
            _grading(
                "incorrect",
                "Wrong usage.",
                errors=("wrong tense",),
                rule="Use past simple.",
                corrected_sentence="I ate an apple.",
                natural_variant="I had an apple.",
            ),
        )

        result = await service.check_answer("u1", deck_id, f"sentence_composition:{card_id}", "I eated an apple.", "ru")

        assert result is not None
        assert result["correct"] is False
        assert result["verdict"] == "incorrect"
        assert result["hint"] == "Wrong usage."
        assert result["errors"] == ["wrong tense"]
        assert result["rule"] == "Use past simple."
        assert result["correct_answer"] == "I ate an apple."
        assert result["natural_variant"] == "I had an apple."


async def test_check_sentence_cache_stores_extended_response(
    session_maker: async_sessionmaker[AsyncSession],
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        card_id = await _add_card(session, deck_id)
        grading = _grading(
            "incorrect",
            "Wrong usage.",
            errors=("wrong tense",),
            rule="Use past simple.",
            corrected_sentence="Fixed.",
            natural_variant=None,
        )
        service = _service(session, grading, cache=DictCache())

        first = await service.check_answer("u1", deck_id, f"sentence_composition:{card_id}", "I eated an apple.", "ru")
        second = await service.check_answer("u1", deck_id, f"sentence_composition:{card_id}", "I eated an apple.", "ru")

        assert first["correct_answer"] == "Fixed."
        assert second["errors"] == ["wrong tense"]
        assert second["correct_answer"] == "Fixed."
        assert grading.grade.await_count == 1


async def test_check_sentence_miss_increments_ai_usage(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        card_id = await _add_card(session, deck_id)
        grading = _grading("correct", "Great!")
        service = _service(session, grading, cache=DictCache())

        await service.check_answer("u1", deck_id, f"sentence_composition:{card_id}", "I ate an apple.", "ru")

        assert await AiEconomyRepository(session).get_daily_count("u1") == 1


async def test_check_sentence_cache_hit_does_not_increment_ai_usage(
    session_maker: async_sessionmaker[AsyncSession],
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        card_id = await _add_card(session, deck_id)
        grading = _grading("correct", "Great!")
        service = _service(session, grading, cache=DictCache())

        await service.check_answer("u1", deck_id, f"sentence_composition:{card_id}", "I ate an apple.", "ru")
        await service.check_answer("u1", deck_id, f"sentence_composition:{card_id}", "I ate an apple.", "ru")

        assert grading.grade.await_count == 1
        assert await AiEconomyRepository(session).get_daily_count("u1") == 1


async def test_check_sentence_failed_grade_is_not_cached(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        card_id = await _add_card(session, deck_id)
        grading = AsyncMock()
        grading.grade.side_effect = SentenceGradingError("boom")
        service = _service(session, grading, cache=DictCache())

        first = await service.check_answer("u1", deck_id, f"sentence_composition:{card_id}", "I ate an apple.", "ru")
        assert first == {"error": "llm_failed"}

        grading.grade.side_effect = None
        grading.grade.return_value = SentenceGrade(verdict="correct", hint="Great!")
        second = await service.check_answer("u1", deck_id, f"sentence_composition:{card_id}", "I ate an apple.", "ru")

        assert second["verdict"] == "correct"
        assert grading.grade.await_count == 2
