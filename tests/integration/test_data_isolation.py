from typing import Any
from datetime import datetime, timezone
from unittest.mock import Mock, AsyncMock

from httpx import AsyncClient, ASGITransport
from fastapi import FastAPI, APIRouter
from sqlalchemy import select
from core.dependecies.auth import get_current_user
from core.dependecies.cards import get_card_service
from core.dependecies.decks import get_deck_service
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from core.dependecies.stories import get_story_service
from ai_language_tutor.domain.card import Card
from ai_language_tutor.domain.deck import DEFAULT_DECK_NAME, Deck
from core.dependecies.conversations import get_conversation_service
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.user_repository import UserRepository

from api.v1.routes.cards import router as cards_router
from api.v1.routes.decks import router as decks_router
from api.v1.routes.stories import router as stories_router
from api.v1.routes.conversations import router as conversations_router


async def _seed_two_owners(session: AsyncSession) -> tuple[int, int, int]:
    deck_a = Deck(user_id="user-a", name="A deck")
    deck_b = Deck(user_id="user-b", name="B deck")
    session.add_all([deck_a, deck_b])
    await session.flush()
    card_a = Card(front="alpha", back="a", deck_id=deck_a.id, due_at=datetime.now(timezone.utc))
    card_b = Card(front="beta", back="b", deck_id=deck_b.id, due_at=datetime.now(timezone.utc))
    session.add_all([card_a, card_b])
    await session.commit()
    return deck_a.id, deck_b.id, card_b.id


async def test_card_fetch_all_is_scoped_to_owner(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_a_id, _deck_b_id, _card_b_id = await _seed_two_owners(session)
        repo = CardRepository(session)

        cards = await repo.fetch_all(deck_a_id, "user-a")

        assert [card.front for card in cards] == ["alpha"]


async def test_card_get_by_id_for_user_hides_foreign_card(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        _deck_a_id, _deck_b_id, card_b_id = await _seed_two_owners(session)
        repo = CardRepository(session)

        assert await repo.get_by_id_for_user(card_b_id, "user-a") is None
        assert await repo.get_by_id_for_user(card_b_id, "user-b") is not None


def build_client(router: APIRouter, dependency: Any, service: AsyncMock) -> AsyncClient:
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[dependency] = lambda: service
    app.dependency_overrides[get_current_user] = lambda: Mock(id="user-a", support_language="ru")
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")  # type: ignore[arg-type]


async def test_conversation_of_other_user_returns_404() -> None:
    service = AsyncMock()
    service.get_conversation.return_value = None
    client = build_client(conversations_router, get_conversation_service, service)

    response = await client.get("/conversations/foreign-id")

    assert response.status_code == 404
    service.get_conversation.assert_called_once_with("foreign-id", "user-a")


async def test_deck_of_other_user_returns_404() -> None:
    service = AsyncMock()
    service.delete_deck.return_value = False
    client = build_client(decks_router, get_deck_service, service)

    response = await client.delete("/decks/999")

    assert response.status_code == 404
    service.delete_deck.assert_called_once_with(999, "user-a")


async def test_card_of_other_user_returns_404() -> None:
    service = AsyncMock()
    service.update_card.return_value = None
    client = build_client(cards_router, get_card_service, service)

    response = await client.put("/cards/999", json={"front": "x", "back": "y", "deck_id": 1})

    assert response.status_code == 404
    args = service.update_card.call_args.args
    assert args[0] == 999
    assert args[3] == "user-a"


async def test_story_of_other_user_returns_404() -> None:
    service = AsyncMock()
    service.get_story.return_value = None
    client = build_client(stories_router, get_story_service, service)

    response = await client.get("/stories/foreign-id")

    assert response.status_code == 404
    service.get_story.assert_called_once_with("foreign-id", "user-a")


async def test_list_conversations_is_scoped_to_user() -> None:
    service = AsyncMock()
    service.list_conversations.return_value = []
    client = build_client(conversations_router, get_conversation_service, service)

    response = await client.get("/conversations/")

    assert response.status_code == 200
    service.list_conversations.assert_called_once_with("user-a")


async def test_list_decks_is_scoped_to_user() -> None:
    service = AsyncMock()
    service.list_decks.return_value = []
    client = build_client(decks_router, get_deck_service, service)

    response = await client.get("/decks/")

    assert response.status_code == 200
    service.list_decks.assert_called_once_with("user-a", "ru")


async def test_first_registrant_claims_legacy_data(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        session.add(Deck(user_id=None, name="Legacy deck"))
        session.add(Card(front="orphan", back="o", deck_id=None, due_at=datetime.now(timezone.utc)))
        await session.commit()

        first = await UserRepository(session).create("first@example.com", "hash")
        assert first is not None

        decks = (await session.execute(select(Deck).where(Deck.user_id == first.id))).scalars().all()
        names = {deck.name for deck in decks}
        assert "Legacy deck" in names
        assert DEFAULT_DECK_NAME in names
        orphan = (await session.execute(select(Card).where(Card.front == "orphan"))).scalars().one()
        default_deck = (
            (await session.execute(select(Deck).where(Deck.user_id == first.id, Deck.name == DEFAULT_DECK_NAME)))
            .scalars()
            .one()
        )
        assert orphan.deck_id == default_deck.id


async def test_second_registrant_does_not_claim_legacy_data(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await UserRepository(session).create("first@example.com", "hash")

        legacy = Deck(user_id=None, name="Late legacy")
        session.add(legacy)
        await session.commit()
        legacy_id = legacy.id

        second = await UserRepository(session).create("second@example.com", "hash")
        assert second is not None

        legacy = (await session.execute(select(Deck).where(Deck.id == legacy_id))).scalars().one()
        assert legacy.user_id is None
        count = (await session.execute(select(Deck).where(Deck.user_id == second.id))).scalars().all()
        assert len(count) == 0
