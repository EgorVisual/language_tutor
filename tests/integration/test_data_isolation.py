from typing import Any
from datetime import datetime, timezone
from unittest.mock import Mock
from collections.abc import Callable

from fastapi import FastAPI, APIRouter
from sqlalchemy.orm import Session
from sqlalchemy.engine import Engine
from fastapi.testclient import TestClient
from core.dependecies.auth import get_current_user
from core.dependecies.cards import get_card_service
from core.dependecies.decks import get_deck_service
from core.dependecies.stories import get_story_service
from core.dependecies.conversations import get_conversation_service
from ai_language_tutor.domain.models.card import Card
from ai_language_tutor.domain.models.deck import DEFAULT_DECK_NAME, Deck
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.user_repository import UserRepository

from api.v1.routes.cards import router as cards_router
from api.v1.routes.decks import router as decks_router
from api.v1.routes.stories import router as stories_router
from api.v1.routes.conversations import router as conversations_router


def _seed_two_owners(engine: Engine) -> tuple[int, int, int]:
    with Session(engine) as session:
        deck_a = Deck(user_id="user-a", name="A deck")
        deck_b = Deck(user_id="user-b", name="B deck")
        session.add_all([deck_a, deck_b])
        session.commit()
        card_a = Card(front="alpha", back="a", deck_id=deck_a.id, due_at=datetime.now(timezone.utc))
        card_b = Card(front="beta", back="b", deck_id=deck_b.id, due_at=datetime.now(timezone.utc))
        session.add_all([card_a, card_b])
        session.commit()
        return deck_a.id, deck_b.id, card_b.id


def test_card_fetch_all_is_scoped_to_owner(db_engine: Engine) -> None:
    deck_a_id, _deck_b_id, _card_b_id = _seed_two_owners(db_engine)
    repo = CardRepository(db_engine=db_engine)

    cards = repo.fetch_all(deck_a_id, "user-a")

    assert [card.front for card in cards] == ["alpha"]


def test_card_get_by_id_for_user_hides_foreign_card(db_engine: Engine) -> None:
    _deck_a_id, _deck_b_id, card_b_id = _seed_two_owners(db_engine)
    repo = CardRepository(db_engine=db_engine)

    assert repo.get_by_id_for_user(card_b_id, "user-a") is None
    assert repo.get_by_id_for_user(card_b_id, "user-b") is not None


def build_client(router: APIRouter, dependency: Callable[..., Any], service: Mock) -> TestClient:
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[dependency] = lambda: service
    app.dependency_overrides[get_current_user] = lambda: Mock(id="user-a")
    return TestClient(app)


def test_conversation_of_other_user_returns_404() -> None:
    service = Mock()
    service.get_conversation.return_value = None
    client = build_client(conversations_router, get_conversation_service, service)

    response = client.get("/conversations/foreign-id")

    assert response.status_code == 404
    service.get_conversation.assert_called_once_with("foreign-id", "user-a")


def test_deck_of_other_user_returns_404() -> None:
    service = Mock()
    service.delete_deck.return_value = False
    client = build_client(decks_router, get_deck_service, service)

    response = client.delete("/decks/999")

    assert response.status_code == 404
    service.delete_deck.assert_called_once_with(999, "user-a")


def test_card_of_other_user_returns_404() -> None:
    service = Mock()
    service.update_card.return_value = None
    client = build_client(cards_router, get_card_service, service)

    response = client.put("/cards/999", json={"front": "x", "back": "y", "deck_id": 1})

    assert response.status_code == 404
    args = service.update_card.call_args.args
    assert args[0] == 999
    assert args[3] == "user-a"


def test_story_of_other_user_returns_404() -> None:
    service = Mock()
    service.get_story.return_value = None
    client = build_client(stories_router, get_story_service, service)

    response = client.get("/stories/foreign-id")

    assert response.status_code == 404
    service.get_story.assert_called_once_with("foreign-id", "user-a")


def test_list_conversations_is_scoped_to_user() -> None:
    service = Mock()
    service.list_conversations.return_value = []
    client = build_client(conversations_router, get_conversation_service, service)

    response = client.get("/conversations/")

    assert response.status_code == 200
    service.list_conversations.assert_called_once_with("user-a")


def test_list_decks_is_scoped_to_user() -> None:
    service = Mock()
    service.list_decks.return_value = []
    client = build_client(decks_router, get_deck_service, service)

    response = client.get("/decks/")

    assert response.status_code == 200
    service.list_decks.assert_called_once_with("user-a")


def test_first_registrant_claims_legacy_data(db_engine: Engine) -> None:
    with Session(db_engine) as session:
        session.add(Deck(user_id=None, name="Legacy deck"))
        session.add(Card(front="orphan", back="o", deck_id=None, due_at=datetime.now(timezone.utc)))
        session.commit()

    first = UserRepository(db_engine).create("first@example.com", "hash")
    assert first is not None

    with Session(db_engine) as session:
        decks = session.query(Deck).filter(Deck.user_id == first.id).all()
        names = {deck.name for deck in decks}
        assert "Legacy deck" in names
        assert DEFAULT_DECK_NAME in names
        orphan = session.query(Card).filter(Card.front == "orphan").one()
        default_deck = session.query(Deck).filter(Deck.user_id == first.id, Deck.name == DEFAULT_DECK_NAME).one()
        assert orphan.deck_id == default_deck.id


def test_second_registrant_does_not_claim_legacy_data(db_engine: Engine) -> None:
    UserRepository(db_engine).create("first@example.com", "hash")

    with Session(db_engine) as session:
        legacy = Deck(user_id=None, name="Late legacy")
        session.add(legacy)
        session.commit()
        legacy_id = legacy.id

    second = UserRepository(db_engine).create("second@example.com", "hash")
    assert second is not None

    with Session(db_engine) as session:
        legacy = session.query(Deck).filter(Deck.id == legacy_id).one()
        assert legacy.user_id is None
        assert session.query(Deck).filter(Deck.user_id == second.id).count() == 0
