from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from ai_language_tutor.domain.card import Card
from ai_language_tutor.domain.deck import Deck
from ai_language_tutor.domain.user import User
from ai_language_tutor.services.exercises.model import ExerciseType
from ai_language_tutor.services.exercises.service import ExerciseSessionService
from ai_language_tutor.services.gamification.service import GamificationService
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository


async def _create_user(session: AsyncSession, user_id: str = "u1") -> None:
    session.add(User(id=user_id, email=f"{user_id}@example.com", password_hash="x"))  # noqa: S106
    await session.commit()


async def _create_deck(session: AsyncSession, user_id: str = "u1") -> int:
    result = await session.execute(Deck.__table__.insert().values(name="D", user_id=user_id))
    await session.commit()
    return int(result.inserted_primary_key[0])


async def _add_card(
    session: AsyncSession,
    deck_id: int,
    front: str,
    back: str = "back",
    translations: dict[str, str] | None = None,
    example: str | None = None,
    is_draft: bool = False,
    review_count: int = 0,
    lapses: int = 0,
) -> None:
    await session.execute(
        Card.__table__.insert().values(
            front=front,
            back=back,
            deck_id=deck_id,
            translations=translations or {},
            example=example,
            is_draft=is_draft,
            review_count=review_count,
            lapses=lapses,
        )
    )
    await session.commit()


def _service(session: AsyncSession) -> ExerciseSessionService:
    return ExerciseSessionService(
        card_repository=CardRepository(session),
        deck_repository=DeckRepository(session),
        gamification_service=GamificationService(session),
    )


async def test_build_session_returns_session_and_tasks(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        await _add_card(session, deck_id, "apple", back="яблоко", translations={"ru": "яблоко"}, review_count=1)
        await _add_card(session, deck_id, "dog", back="собака", translations={"ru": "собака"}, review_count=1)
        service = _service(session)

        result = await service.build_session("u1", deck_id, [ExerciseType.TRANSLATION_CHOICE], 10, "ru")

        assert result is not None
        assert result["session_id"]
        assert len(result["tasks"]) == 2
        assert all(task["type"] == "translation_choice" for task in result["tasks"])


async def test_build_session_limit_above_deck_size_ok(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        await _add_card(session, deck_id, "apple", review_count=1)
        service = _service(session)

        result = await service.build_session("u1", deck_id, [ExerciseType.SPELLING], 25, "ru")

        assert result is not None
        assert len(result["tasks"]) == 1


async def test_build_session_excludes_draft_cards(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        await _add_card(session, deck_id, "apple", back="яблоко", translations={"ru": "яблоко"}, review_count=1)
        await _add_card(session, deck_id, "dog", back="собака", translations={"ru": "собака"}, is_draft=True)
        service = _service(session)

        result = await service.build_session("u1", deck_id, [ExerciseType.TRANSLATION_CHOICE], 10, "ru")

        assert result is not None
        assert len(result["tasks"]) == 1
        assert all(task["type"] == "translation_choice" for task in result["tasks"])


async def test_build_session_multiple_types_rotate_selected_only(
    session_maker: async_sessionmaker[AsyncSession],
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        await _add_card(session, deck_id, "apple", back="яблоко", translations={"ru": "яблоко"}, review_count=1)
        await _add_card(session, deck_id, "dog", back="собака", translations={"ru": "собака"}, review_count=1)
        await _add_card(session, deck_id, "cat", back="кот", translations={"ru": "кот"}, review_count=1)
        service = _service(session)

        selected = [ExerciseType.TRANSLATION_CHOICE, ExerciseType.SPELLING]
        result = await service.build_session("u1", deck_id, selected, 10, "ru")

        assert result is not None
        assert result["tasks"]
        allowed = {"translation_choice", "spelling"}
        assert all(task["type"] in allowed for task in result["tasks"])
        assert {task["type"] for task in result["tasks"]} == allowed


async def test_build_session_empty_when_no_reviewed_cards(
    session_maker: async_sessionmaker[AsyncSession],
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        await _add_card(session, deck_id, "apple", back="яблоко", translations={"ru": "яблоко"}, review_count=0)
        service = _service(session)

        result = await service.build_session("u1", deck_id, [ExerciseType.TRANSLATION_CHOICE], 10, "ru")

        assert result is not None
        assert result["session_id"]
        assert result["tasks"] == []


async def test_build_session_limited_to_reviewed_cards_without_duplicates(
    session_maker: async_sessionmaker[AsyncSession],
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        await _add_card(session, deck_id, "apple", review_count=1)
        await _add_card(session, deck_id, "dog", review_count=1)
        service = _service(session)

        result = await service.build_session("u1", deck_id, [ExerciseType.SPELLING], 25, "ru")

        assert result is not None
        assert len(result["tasks"]) == 2
        task_ids = [task["task_id"] for task in result["tasks"]]
        assert len(task_ids) == len(set(task_ids))


async def test_build_session_excludes_unreviewed_cards(
    session_maker: async_sessionmaker[AsyncSession],
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        await _add_card(session, deck_id, "apple", back="яблоко", translations={"ru": "яблоко"}, review_count=1)
        await _add_card(session, deck_id, "dog", back="собака", translations={"ru": "собака"}, review_count=0)
        service = _service(session)

        result = await service.build_session("u1", deck_id, [ExerciseType.TRANSLATION_CHOICE], 10, "ru")

        assert result is not None
        assert len(result["tasks"]) == 1
        assert result["tasks"][0]["prompt"] == "apple"


async def test_build_session_foreign_deck_returns_none(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session, user_id="someone-else")
        await _add_card(session, deck_id, "apple")
        service = _service(session)

        assert await service.build_session("u1", deck_id, [ExerciseType.TRANSLATION_CHOICE], 10, "ru") is None


async def test_check_answer_correct_and_incorrect(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        await _add_card(session, deck_id, "apple", back="яблоко", translations={"ru": "яблоко"})
        service = _service(session)

        correct = await service.check_answer("u1", deck_id, "spelling:1", "Apple", "ru")
        assert correct is not None
        assert correct["correct"] is True
        assert correct["correct_answer"] == "apple"

        wrong = await service.check_answer("u1", deck_id, "spelling:1", "dog", "ru")
        assert wrong is not None
        assert wrong["correct"] is False


async def test_complete_session_awards_xp_once(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        service = _service(session)

        first = await service.complete_session("u1", deck_id, "sess-1")
        assert first == {"xp_gained": 5}

        second = await service.complete_session("u1", deck_id, "sess-1")
        assert second == {"xp_gained": 0}


async def test_complete_session_foreign_deck_returns_none(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session, user_id="someone-else")
        service = _service(session)

        assert await service.complete_session("u1", deck_id, "sess-1") is None
