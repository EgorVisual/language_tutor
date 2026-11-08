from unittest.mock import Mock
from collections.abc import Callable

from fastapi import FastAPI
from sqlalchemy.orm import Session
from sqlalchemy.engine import Engine
from fastapi.testclient import TestClient
from core.dependecies.stories import get_story_service
from ai_language_tutor.domain.deck import Deck
from ai_language_tutor.domain.user import User
from ai_language_tutor.domain.story import Story
from ai_language_tutor.services.cards.service import CardService
from ai_language_tutor.services.stories.service import StoryService
from ai_language_tutor.services.gamification.service import GamificationService
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository
from ai_language_tutor.domain.repositories.story_repository import StoryRepository
from ai_language_tutor.domain.repositories.story_preset_repository import StoryPresetRepository

from api.v1.routes.stories import router as stories_router


def _create_user_and_story(db_engine: Engine, user_id: str = "user-1") -> str:
    with Session(db_engine) as session:
        user = User(id=user_id, email=f"{user_id}@example.com", password_hash="x")  # noqa: S106
        session.add(user)
        session.flush()
        deck = Deck(name="Deck", language="en", user_id=user_id)
        session.add(deck)
        session.flush()
        story = Story(deck_id=deck.id, title="Story", size="medium", level=3, language="en")
        session.add(story)
        session.commit()
        return story.id  # type: ignore[no-any-return]


def _build_client(db_engine: Engine, factory: Callable[[FastAPI], TestClient]) -> TestClient:
    gamification = GamificationService(db_engine)
    card_repository = CardRepository(db_engine)
    deck_repository = DeckRepository(db_engine)
    card_service = CardService(
        card_repository,
        deck_repository=deck_repository,
        translator=Mock(),
        gamification_service=gamification,
    )
    story_service = StoryService(
        story_repository=StoryRepository(db_engine),
        card_repository=card_repository,
        deck_repository=deck_repository,
        preset_repository=StoryPresetRepository(db_engine),
        generator=Mock(),
        card_service=card_service,
        translator=Mock(),
        gamification_service=gamification,
    )
    app = FastAPI()
    app.include_router(stories_router, prefix="/api/v1")
    app.dependency_overrides[get_story_service] = lambda: story_service
    return factory(app)


def test_complete_story_awards_xp(db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]) -> None:
    story_id = _create_user_and_story(db_engine)
    client = _build_client(db_engine, auth_client_factory)

    response = client.post(f"/api/v1/stories/{story_id}/complete")

    assert response.status_code == 200
    body = response.json()
    assert body["story_id"] == story_id
    assert body["xp_gained"] == 25


def test_complete_story_is_idempotent(db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]) -> None:
    story_id = _create_user_and_story(db_engine)
    client = _build_client(db_engine, auth_client_factory)

    first = client.post(f"/api/v1/stories/{story_id}/complete")
    second = client.post(f"/api/v1/stories/{story_id}/complete")

    assert first.json()["xp_gained"] == 25
    assert second.json()["xp_gained"] == 0


def test_complete_story_missing_returns_404(
    db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]
) -> None:
    _create_user_and_story(db_engine)
    client = _build_client(db_engine, auth_client_factory)

    assert client.post("/api/v1/stories/missing/complete").status_code == 404
