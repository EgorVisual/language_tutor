from unittest.mock import Mock
from collections.abc import Callable

from fastapi import FastAPI
from sqlalchemy.engine import Engine
from fastapi.testclient import TestClient
from core.dependecies.cards import get_card_service
from core.dependecies.decks import get_daily_goal_service
from ai_language_tutor.services.cards.service import CardService
from ai_language_tutor.services.decks.daily_goal.service import DailyGoalService
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository

from api.v1.routes.cards import router as cards_router
from api.v1.routes.decks import router as decks_router


def build_client(db_engine: Engine, factory: Callable[[FastAPI], TestClient]) -> TestClient:
    card_repository = CardRepository(db_engine)
    deck_repository = DeckRepository(db_engine)
    daily_goal_service = DailyGoalService(
        deck_repository=deck_repository,
        card_repository=card_repository,
    )
    card_service = CardService(
        repository=card_repository,
        deck_repository=deck_repository,
        translator=Mock(),
        daily_goal_service=daily_goal_service,
    )
    app = FastAPI()
    app.include_router(decks_router, prefix="/api/v1")
    app.include_router(cards_router, prefix="/api/v1")
    app.dependency_overrides[get_daily_goal_service] = lambda: daily_goal_service
    app.dependency_overrides[get_card_service] = lambda: card_service
    return factory(app)


def _create_deck(db_engine: Engine, user_id: str = "user-1", name: str = "Deck") -> int:
    return DeckRepository(db_engine).create(user_id, name).id  # type: ignore[no-any-return]


def test_get_daily_goal_defaults_to_null(
    db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]
) -> None:
    deck_id = _create_deck(db_engine)
    client = build_client(db_engine, auth_client_factory)

    response = client.get(f"/api/v1/decks/{deck_id}/daily-goal")

    assert response.status_code == 200
    body = response.json()
    assert body["deck_id"] == deck_id
    assert body["daily_goal"] is None
    assert body["reviewed"] == 0
    assert body["reached"] is False


def test_put_daily_goal_persists_value(db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]) -> None:
    deck_id = _create_deck(db_engine)
    client = build_client(db_engine, auth_client_factory)

    response = client.put(f"/api/v1/decks/{deck_id}/daily-goal", json={"daily_goal": 50})

    assert response.status_code == 200
    body = response.json()
    assert body["daily_goal"] == 50
    assert body["reviewed"] == 0

    follow_up = client.get(f"/api/v1/decks/{deck_id}/daily-goal")
    assert follow_up.json()["daily_goal"] == 50


def test_put_daily_goal_can_remove_goal(
    db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]
) -> None:
    deck_id = _create_deck(db_engine)
    client = build_client(db_engine, auth_client_factory)
    client.put(f"/api/v1/decks/{deck_id}/daily-goal", json={"daily_goal": 20})

    response = client.put(f"/api/v1/decks/{deck_id}/daily-goal", json={"daily_goal": None})

    assert response.status_code == 200
    assert response.json()["daily_goal"] is None


def test_get_daily_goal_missing_deck_returns_404(
    db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]
) -> None:
    client = build_client(db_engine, auth_client_factory)

    assert client.get("/api/v1/decks/9999/daily-goal").status_code == 404


def test_put_daily_goal_missing_deck_returns_404(
    db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]
) -> None:
    client = build_client(db_engine, auth_client_factory)

    response = client.put("/api/v1/decks/9999/daily-goal", json={"daily_goal": 10})

    assert response.status_code == 404


def test_put_daily_goal_rejects_out_of_range(
    db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]
) -> None:
    deck_id = _create_deck(db_engine)
    client = build_client(db_engine, auth_client_factory)

    assert client.put(f"/api/v1/decks/{deck_id}/daily-goal", json={"daily_goal": 0}).status_code == 422
    assert client.put(f"/api/v1/decks/{deck_id}/daily-goal", json={"daily_goal": 501}).status_code == 422


def test_daily_goal_is_isolated_between_users(
    db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]
) -> None:
    foreign_deck_id = _create_deck(db_engine, user_id="other-user")
    client = build_client(db_engine, auth_client_factory)

    assert client.get(f"/api/v1/decks/{foreign_deck_id}/daily-goal").status_code == 404
    assert client.put(f"/api/v1/decks/{foreign_deck_id}/daily-goal", json={"daily_goal": 10}).status_code == 404


def test_review_updates_daily_goal_progress(
    db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]
) -> None:
    deck_id = _create_deck(db_engine)
    card = CardRepository(db_engine).create(front="word", back="meaning", deck_id=deck_id)
    client = build_client(db_engine, auth_client_factory)
    client.put(f"/api/v1/decks/{deck_id}/daily-goal", json={"daily_goal": 2})

    result = client.post(f"/api/v1/cards/{card.id}/review", json={"grade": "good"})

    assert result.status_code == 200
    body = result.json()
    assert body["daily_goal"] is not None
    assert body["daily_goal"]["reviewed"] == 1
    assert body["daily_goal"]["reached"] is False


def test_again_review_does_not_update_daily_goal(
    db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]
) -> None:
    deck_id = _create_deck(db_engine)
    card = CardRepository(db_engine).create(front="word", back="meaning", deck_id=deck_id)
    client = build_client(db_engine, auth_client_factory)
    client.put(f"/api/v1/decks/{deck_id}/daily-goal", json={"daily_goal": 2})

    result = client.post(f"/api/v1/cards/{card.id}/review", json={"grade": "again"})

    assert result.status_code == 200
    assert result.json()["daily_goal"] is None

    progress = client.get(f"/api/v1/decks/{deck_id}/daily-goal")
    assert progress.json()["reviewed"] == 0


def test_repeat_review_same_day_does_not_double_count(
    db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]
) -> None:
    deck_id = _create_deck(db_engine)
    card = CardRepository(db_engine).create(front="word", back="meaning", deck_id=deck_id)
    client = build_client(db_engine, auth_client_factory)
    client.put(f"/api/v1/decks/{deck_id}/daily-goal", json={"daily_goal": 2})

    first = client.post(f"/api/v1/cards/{card.id}/review", json={"grade": "good"})
    second = client.post(f"/api/v1/cards/{card.id}/review", json={"grade": "good"})

    assert first.json()["daily_goal"]["reviewed"] == 1
    assert second.json()["daily_goal"]["reviewed"] == 1
