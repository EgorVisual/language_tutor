from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from ai_language_tutor.domain.card import Card
from ai_language_tutor.domain.deck import Deck
from ai_language_tutor.services.cards.service import CardService
from ai_language_tutor.domain.repositories.card_repository import CardRepository


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def _create_deck(session: AsyncSession) -> int:
    result = await session.execute(Deck.__table__.insert().values(name="D"))
    await session.commit()
    return int(result.inserted_primary_key[0])


async def _add_card(
    session: AsyncSession,
    deck_id: int,
    front: str,
    due_at: datetime,
    repetitions: int = 0,
    interval_minutes: int = 0,
    difficulty: int | None = None,
) -> None:
    await session.execute(
        Card.__table__.insert().values(
            front=front,
            back="back",
            deck_id=deck_id,
            due_at=due_at,
            repetitions=repetitions,
            interval_minutes=interval_minutes,
            difficulty=difficulty,
        )
    )
    await session.commit()


def _service(repo: CardRepository) -> CardService:
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = AsyncMock(id=1)
    return CardService(repository=repo, deck_repository=deck_repo)


async def test_get_any_excludes_not_due_cards(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        now = _now()
        await _add_card(session, deck_id, "due1", now - timedelta(days=1), repetitions=1)
        await _add_card(session, deck_id, "future1", now + timedelta(days=10), repetitions=1)
        repo = CardRepository(session)

        result = await repo.get_any(deck_id, limit=10, now=now)

        assert [c.front for c in result] == ["due1"]


async def test_get_any_returns_empty_when_nothing_due(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        now = _now()
        await _add_card(session, deck_id, "future1", now + timedelta(days=10))
        repo = CardRepository(session)

        result = await repo.get_any(deck_id, limit=10, now=now)

        assert result == []


async def test_get_by_front_and_back_matches_back(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        now = _now()
        await session.execute(
            Card.__table__.insert().values(
                front="bank",
                back="банк",
                deck_id=deck_id,
                due_at=now,
                translations={"ru": "банк"},
            )
        )
        await session.commit()
        repo = CardRepository(session)

        found = await repo.get_by_front_and_back("Bank", deck_id, "банк")

        assert found is not None
        assert found.front == "bank"
        assert found.back == "банк"

        missing = await repo.get_by_front_and_back("Bank", deck_id, "берег")
        assert missing is None


async def test_build_session_does_not_include_not_due_cards(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        now = _now()
        await _add_card(session, deck_id, "due_old", now - timedelta(days=5), repetitions=1)
        await _add_card(session, deck_id, "future1", now + timedelta(days=1))
        await _add_card(session, deck_id, "future2", now + timedelta(days=3))
        await _add_card(session, deck_id, "future3", now + timedelta(days=5))
        service = _service(CardRepository(session))

        result = await service.build_session(deck_id=deck_id, user_id="u1", limit=20, new_pct=20)

        assert [c["front"] for c in result] == ["due_old"]


async def _add_difficulty_set(
    session: AsyncSession, deck_id: int, now: datetime, repetitions: int, interval_minutes: int
) -> None:
    await _add_card(session, deck_id, "easy", now - timedelta(days=1), repetitions, interval_minutes, 2)
    await _add_card(session, deck_id, "hard", now - timedelta(days=1), repetitions, interval_minutes, 9)
    await _add_card(session, deck_id, "medium", now - timedelta(days=1), repetitions, interval_minutes, 5)


async def test_get_due_new_default_focus_keeps_due_order(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        now = _now()
        await _add_card(session, deck_id, "first", now - timedelta(days=3), difficulty=2)
        await _add_card(session, deck_id, "second", now - timedelta(days=1), difficulty=9)
        repo = CardRepository(session)

        result = await repo.get_due_new(deck_id, limit=10, now=now)

        assert [c.front for c in result] == ["first", "second"]


async def test_get_due_new_orders_by_difficulty_focus(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        now = _now()
        await _add_difficulty_set(session, deck_id, now, repetitions=0, interval_minutes=0)
        repo = CardRepository(session)

        result = await repo.get_due_new(deck_id, limit=10, now=now, difficulty_focus="hard")

        assert [c.front for c in result] == ["hard", "medium", "easy"]


async def test_get_due_learning_orders_by_difficulty_focus(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        now = _now()
        await _add_difficulty_set(session, deck_id, now, repetitions=0, interval_minutes=10)
        repo = CardRepository(session)

        result = await repo.get_due_learning(deck_id, limit=10, now=now, difficulty_focus="low")

        assert [c.front for c in result] == ["easy", "medium", "hard"]


async def test_get_due_learning_includes_review_cards(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        now = _now()
        await _add_difficulty_set(session, deck_id, now, repetitions=2, interval_minutes=100)
        repo = CardRepository(session)

        result = await repo.get_due_learning(deck_id, limit=10, now=now, difficulty_focus="hard")

        assert [c.front for c in result] == ["hard", "medium", "easy"]


async def test_get_due_learning_excludes_waiting_cards(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        now = _now()
        await _add_card(session, deck_id, "due", now - timedelta(days=1), repetitions=2)
        await _add_card(session, deck_id, "waiting", now + timedelta(days=10), repetitions=2)
        repo = CardRepository(session)

        result = await repo.get_due_learning(deck_id, limit=10, now=now)

        assert [c.front for c in result] == ["due"]


async def test_get_due_learning_orders_oldest_first(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        now = _now()
        await _add_card(session, deck_id, "fresh", now - timedelta(hours=1), repetitions=1)
        await _add_card(session, deck_id, "overdue", now - timedelta(days=30), repetitions=1)
        repo = CardRepository(session)

        result = await repo.get_due_learning(deck_id, limit=10, now=now)

        assert [c.front for c in result] == ["overdue", "fresh"]


async def test_get_any_orders_by_difficulty_focus(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        now = _now()
        await _add_difficulty_set(session, deck_id, now, repetitions=2, interval_minutes=100)
        repo = CardRepository(session)

        result = await repo.get_any(deck_id, limit=10, now=now, difficulty_focus="medium")

        assert [c.front for c in result] == ["medium", "easy", "hard"]


async def test_build_session_difficulty_focus_reorders_and_keeps_unscored_last(
    session_maker: async_sessionmaker[AsyncSession],
) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        now = _now()
        await _add_card(session, deck_id, "easy", now - timedelta(days=1), repetitions=2, difficulty=2)
        await _add_card(session, deck_id, "hard", now - timedelta(days=1), repetitions=2, difficulty=9)
        await _add_card(session, deck_id, "unscored", now - timedelta(days=1), repetitions=2)
        service = _service(CardRepository(session))

        result = await service.build_session(deck_id=deck_id, user_id="u1", limit=3, new_pct=0, difficulty_focus="hard")

        assert [c["front"] for c in result] == ["hard", "easy", "unscored"]


async def test_build_session_all_difficulty_focuses_smoke(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        now = _now()
        await _add_card(session, deck_id, "hard", now - timedelta(days=4), 2, 100, 9)
        await _add_card(session, deck_id, "medium", now - timedelta(days=3), 2, 100, 5)
        await _add_card(session, deck_id, "low", now - timedelta(days=2), 2, 100, 2)
        await _add_card(session, deck_id, "unscored", now - timedelta(days=1), 2, 100)
        service = _service(CardRepository(session))

        async def session_cards(focus: str) -> list[str]:
            result = await service.build_session(
                deck_id=deck_id, user_id="u1", limit=4, new_pct=0, difficulty_focus=focus
            )
            return [c["front"] for c in result]

        assert await session_cards("any") == ["hard", "medium", "low", "unscored"]
        assert await session_cards("hard") == ["hard", "medium", "low", "unscored"]
        assert await session_cards("medium") == ["medium", "low", "unscored", "hard"]
        assert await session_cards("low") == ["low", "unscored", "medium", "hard"]


async def test_fetch_all_filters_by_status_new(session_maker: async_sessionmaker[AsyncSession]) -> None:
    from ai_language_tutor.services.cards.utils.card_status import CardStatus

    async with session_maker() as session:
        deck_id = await _create_deck(session)
        now = _now()
        await _add_card(session, deck_id, "new1", now - timedelta(days=1))
        await _add_card(session, deck_id, "seen_due", now - timedelta(days=1), repetitions=1)
        await _add_card(session, deck_id, "seen_waiting", now + timedelta(days=2), repetitions=1)
        repo = CardRepository(session)

        result = await repo.fetch_all(deck_id, status=CardStatus.NEW, now=now)

        assert [c.front for c in result] == ["new1"]


async def test_fetch_all_filters_by_status_learning(session_maker: async_sessionmaker[AsyncSession]) -> None:
    from ai_language_tutor.services.cards.utils.card_status import CardStatus

    async with session_maker() as session:
        deck_id = await _create_deck(session)
        now = _now()
        await _add_card(session, deck_id, "new1", now - timedelta(days=1))
        await _add_card(session, deck_id, "seen_due", now - timedelta(days=1), repetitions=1)
        await _add_card(session, deck_id, "seen_waiting", now + timedelta(days=2), repetitions=1)
        repo = CardRepository(session)

        result = await repo.fetch_all(deck_id, status=CardStatus.LEARNING, now=now)

        assert [c.front for c in result] == ["seen_due"]


async def test_fetch_all_filters_by_status_waiting(session_maker: async_sessionmaker[AsyncSession]) -> None:
    from ai_language_tutor.services.cards.utils.card_status import CardStatus

    async with session_maker() as session:
        deck_id = await _create_deck(session)
        now = _now()
        await _add_card(session, deck_id, "new1", now - timedelta(days=1))
        await _add_card(session, deck_id, "seen_due", now - timedelta(days=1), repetitions=1)
        await _add_card(session, deck_id, "seen_waiting", now + timedelta(days=2), repetitions=1)
        repo = CardRepository(session)

        result = await repo.fetch_all(deck_id, status=CardStatus.WAITING, now=now)

        assert [c.front for c in result] == ["seen_waiting"]


async def test_count_stats_learning_counts_all_seen_cards(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        now = _now()
        await _add_card(session, deck_id, "new_due", now - timedelta(days=1))
        await _add_card(session, deck_id, "learning_due", now - timedelta(days=1), repetitions=0, interval_minutes=10)
        await _add_card(
            session, deck_id, "review_waiting", now + timedelta(days=2), repetitions=3, interval_minutes=100
        )
        await _add_card(session, deck_id, "new_waiting", now + timedelta(days=2))
        repo = CardRepository(session)

        stats = await repo.count_stats(deck_id, now)

        assert stats["total"] == 4
        assert stats["new"] == 2
        assert stats["learning"] == 2
        assert stats["due"] == 2


async def test_fetch_all_ordered_by_due_at(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        now = _now()
        await _add_card(session, deck_id, "later", now + timedelta(days=1))
        await _add_card(session, deck_id, "sooner", now - timedelta(days=1), repetitions=1)
        repo = CardRepository(session)

        result = await repo.fetch_all(deck_id)

        assert [c.front for c in result] == ["sooner", "later"]


async def test_card_to_dict_includes_status(session_maker: async_sessionmaker[AsyncSession]) -> None:
    from ai_language_tutor.services.cards.mappers.card_mapper import card_to_dict

    async with session_maker() as session:
        deck_id = await _create_deck(session)
        now = _now()
        await _add_card(session, deck_id, "word", now - timedelta(days=1), repetitions=2)
        repo = CardRepository(session)

        card = (await repo.fetch_all(deck_id))[0]
        payload = card_to_dict(card, now)

        assert payload["status"] == "learning"
        assert "learning" not in payload


async def test_card_to_dict_status_waiting(session_maker: async_sessionmaker[AsyncSession]) -> None:
    from ai_language_tutor.services.cards.mappers.card_mapper import card_to_dict

    async with session_maker() as session:
        deck_id = await _create_deck(session)
        now = _now()
        await _add_card(session, deck_id, "word", now + timedelta(days=3), repetitions=2)
        repo = CardRepository(session)

        card = (await repo.fetch_all(deck_id))[0]
        payload = card_to_dict(card, now)

        assert payload["status"] == "waiting"
