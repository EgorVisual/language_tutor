from datetime import datetime, timezone
from unittest.mock import Mock, AsyncMock

from httpx import AsyncClient, ASGITransport
import pytest
from fastapi import FastAPI
from core.dependecies.auth import get_current_user
from core.dependecies.cards import get_card_service
from ai_language_tutor.services.cards.service import (
    CardService,
    DeckNotFoundError,
    CardAlreadyExistsError,
    TranslationUnavailableError,
)
from ai_language_tutor.services.decks.translation.translator import TranslatedWord

from api.v1.routes.cards import router


def make_card(translations: dict[str, str] | None) -> Mock:
    card = Mock()
    card.id = 1
    card.front = "bank"
    card.back = "банк"
    card.translations = translations or {}
    card.example = None
    card.transcription = None
    card.difficulty = None
    card.part_of_speech = None
    card.deck_id = 5
    card.ease_factor = 2.5
    card.interval_minutes = 0
    card.repetitions = 0
    card.review_count = 0
    card.lapses = 0
    card.due_at = datetime.now(timezone.utc)
    card.created_at = datetime.now(timezone.utc)
    return card


def build_service(repo: AsyncMock, deck_repo: AsyncMock, translator: AsyncMock) -> CardService:
    return CardService(repository=repo, deck_repository=deck_repo, translator=translator)


async def test_create_card_from_selection_translates_and_creates() -> None:
    repo = AsyncMock()
    repo.get_by_front.return_value = None
    repo.create.return_value = make_card({"ru": "банк"})
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=5, language="en")
    translator = AsyncMock()
    translator.translate_batch.return_value = [TranslatedWord(word="bank", translation="банк")]
    service = build_service(repo, deck_repo, translator)

    result = await service.create_card_from_selection(
        "bank", deck_id=5, sentence="I go to the bank.", user_id="u1", support_language="ru"
    )

    assert result["front"] == "bank"
    assert result["translation"] == "банк"
    assert deck_repo.get_by_id.call_count == 2
    translator.translate_batch.assert_awaited_once_with(
        [("bank", "I go to the bank.")],
        source_language="en",
        target_language="ru",
    )
    repo.create.assert_awaited_once_with(
        front="bank",
        back="банк",
        deck_id=5,
        example="I go to the bank.",
        transcription=None,
        difficulty=None,
        part_of_speech=None,
        translations={"ru": "банк"},
    )


async def test_create_card_from_selection_without_sentence() -> None:
    repo = AsyncMock()
    repo.get_by_front.return_value = None
    repo.create.return_value = make_card({"ru": "банк"})
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=5, language="en")
    translator = AsyncMock()
    translator.translate_batch.return_value = [TranslatedWord(word="bank", translation="банк")]
    service = build_service(repo, deck_repo, translator)

    await service.create_card_from_selection("bank", deck_id=5, user_id="u1", support_language="ru")

    translator.translate_batch.assert_awaited_once_with(
        [("bank", "")],
        source_language="en",
        target_language="ru",
    )
    repo.create.assert_awaited_once_with(
        front="bank",
        back="банк",
        deck_id=5,
        example=None,
        transcription=None,
        difficulty=None,
        part_of_speech=None,
        translations={"ru": "банк"},
    )


async def test_create_card_from_selection_raises_when_deck_missing() -> None:
    repo = AsyncMock()
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = None
    translator = AsyncMock()
    service = build_service(repo, deck_repo, translator)

    with pytest.raises(DeckNotFoundError):
        await service.create_card_from_selection("bank", deck_id=99, user_id="u1")

    translator.translate_batch.assert_not_awaited()


async def test_create_card_from_selection_raises_when_translation_fails() -> None:
    repo = AsyncMock()
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=5, language="en")
    translator = AsyncMock()
    translator.translate_batch.return_value = []
    service = build_service(repo, deck_repo, translator)

    with pytest.raises(TranslationUnavailableError):
        await service.create_card_from_selection("bank", deck_id=5, user_id="u1")

    repo.create.assert_not_called()


async def test_create_card_from_selection_raises_on_duplicate() -> None:
    repo = AsyncMock()
    repo.get_by_front.return_value = Mock()
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=5, language="en")
    translator = AsyncMock()
    translator.translate_batch.return_value = [TranslatedWord(word="bank", translation="банк")]
    service = build_service(repo, deck_repo, translator)

    with pytest.raises(CardAlreadyExistsError):
        await service.create_card_from_selection("bank", deck_id=5, user_id="u1")

    repo.create.assert_not_called()


def build_client(service_mock: AsyncMock) -> AsyncClient:
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_card_service] = lambda: service_mock
    app.dependency_overrides[get_current_user] = lambda: Mock(id="u1", support_language="ru")
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")  # type: ignore[arg-type]


async def test_from_selection_endpoint_delegates() -> None:
    service = AsyncMock()
    service.create_card_from_selection.return_value = {"id": 9}
    client = build_client(service)

    response = await client.post(
        "/cards/from-selection",
        json={"front": "bank", "sentence": "I go to the bank.", "deck_id": 5},
    )

    assert response.status_code == 201
    assert response.json() == {"id": 9}
    service.create_card_from_selection.assert_awaited_once_with(
        front="bank",
        deck_id=5,
        sentence="I go to the bank.",
        user_id="u1",
        support_language="ru",
    )


async def test_from_selection_endpoint_duplicate_returns_409() -> None:
    service = AsyncMock()
    service.create_card_from_selection.side_effect = CardAlreadyExistsError("bank")
    client = build_client(service)

    response = await client.post("/cards/from-selection", json={"front": "bank", "deck_id": 5})

    assert response.status_code == 409


async def test_from_selection_endpoint_deck_missing_returns_404() -> None:
    service = AsyncMock()
    service.create_card_from_selection.side_effect = DeckNotFoundError(99)
    client = build_client(service)

    response = await client.post("/cards/from-selection", json={"front": "bank", "deck_id": 99})

    assert response.status_code == 404


async def test_from_selection_endpoint_translation_failure_returns_502() -> None:
    service = AsyncMock()
    service.create_card_from_selection.side_effect = TranslationUnavailableError("bank")
    client = build_client(service)

    response = await client.post("/cards/from-selection", json={"front": "bank", "deck_id": 5})

    assert response.status_code == 502
