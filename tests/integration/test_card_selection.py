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
    TranslationUnavailableError,
)
from ai_language_tutor.services.decks.translation.translator import TranslatedWord

from api.v1.routes.cards import router


def make_card(translations: dict[str, str] | None, back: str = "банк") -> Mock:
    card = Mock()
    card.id = 1
    card.front = "bank"
    card.back = back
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
    repo.get_by_front_and_back.return_value = None
    repo.create.return_value = make_card({"ru": "финансовое учреждение"})
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=5, language="en")
    translator = AsyncMock()
    translator.translate_batch.return_value = [TranslatedWord(word="bank", translation="финансовое учреждение")]
    service = build_service(repo, deck_repo, translator)

    result, created = await service.create_card_from_selection(
        "bank", value="банк", deck_id=5, sentence="I go to the bank.", user_id="u1", support_language="ru"
    )

    assert created is True
    assert result["front"] == "bank"
    assert result["back"] == "банк"
    assert result["translation"] == "финансовое учреждение"
    assert deck_repo.get_by_id.call_count == 1
    translator.translate_batch.assert_awaited_once_with(
        [("bank", "I go to the bank.")],
        source_language="en",
        target_language="ru",
    )
    repo.get_by_front_and_back.assert_awaited_once_with(front="bank", deck_id=5, back="банк", user_id="u1")
    repo.create.assert_awaited_once_with(
        front="bank",
        back="банк",
        deck_id=5,
        example="I go to the bank.",
        translations={"ru": "финансовое учреждение"},
    )


async def test_create_card_from_selection_with_translation_skips_llm() -> None:
    repo = AsyncMock()
    repo.get_by_front_and_back.return_value = None
    repo.create.return_value = make_card({"ru": "банк"})
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=5, language="en")
    translator = AsyncMock()
    service = build_service(repo, deck_repo, translator)

    result, created = await service.create_card_from_selection(
        "bank", value="банк", deck_id=5, translation="банк", user_id="u1", support_language="ru"
    )

    assert created is True
    assert result["back"] == "банк"
    assert result["translation"] == "банк"
    translator.translate_batch.assert_not_awaited()
    repo.create.assert_awaited_once_with(
        front="bank",
        back="банк",
        deck_id=5,
        example=None,
        translations={"ru": "банк"},
    )


async def test_create_card_from_selection_reuses_card_and_updates_example() -> None:
    existing = make_card({"ru": "банк"})
    existing.example = "I go to the bank."
    repo = AsyncMock()
    repo.get_by_front_and_back.return_value = existing
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=5, language="en")
    translator = AsyncMock()
    service = build_service(repo, deck_repo, translator)

    result, created = await service.create_card_from_selection(
        "bank",
        value="банк",
        deck_id=5,
        sentence="We banked the river.",
        translation="банк",
        user_id="u1",
        support_language="ru",
    )

    assert created is False
    assert result["example"] == "We banked the river."
    assert existing.example == "We banked the river."
    assert existing.ease_factor == 2.5
    assert existing.interval_minutes == 0
    assert existing.repetitions == 0
    repo.save.assert_awaited_once_with(existing)
    repo.create.assert_not_called()
    translator.translate_batch.assert_not_awaited()


async def test_create_card_from_selection_same_example_is_idempotent() -> None:
    existing = make_card({"ru": "банк"})
    existing.example = "I go to the bank."
    repo = AsyncMock()
    repo.get_by_front_and_back.return_value = existing
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=5, language="en")
    translator = AsyncMock()
    service = build_service(repo, deck_repo, translator)

    _, created = await service.create_card_from_selection(
        "bank",
        value="банк",
        deck_id=5,
        sentence="I go to the bank.",
        translation="банк",
        user_id="u1",
        support_language="ru",
    )

    assert created is False
    repo.save.assert_not_called()
    repo.create.assert_not_called()
    translator.translate_batch.assert_not_awaited()


async def test_create_card_from_selection_different_value_creates_separate_card() -> None:
    repo = AsyncMock()
    repo.get_by_front_and_back.return_value = None
    repo.create.return_value = make_card({"ru": "берег"}, back="берег")
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=5, language="en")
    translator = AsyncMock()
    service = build_service(repo, deck_repo, translator)

    result, created = await service.create_card_from_selection(
        "bank", value="берег", deck_id=5, translation="берег", user_id="u1", support_language="ru"
    )

    assert created is True
    assert result["back"] == "берег"
    assert result["translation"] == "берег"
    repo.create.assert_awaited_once_with(
        front="bank",
        back="берег",
        deck_id=5,
        example=None,
        translations={"ru": "берег"},
    )


async def test_create_card_from_selection_raises_when_deck_missing() -> None:
    repo = AsyncMock()
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = None
    translator = AsyncMock()
    service = build_service(repo, deck_repo, translator)

    with pytest.raises(DeckNotFoundError):
        await service.create_card_from_selection("bank", value="банк", deck_id=99, user_id="u1")

    translator.translate_batch.assert_not_awaited()


async def test_create_card_from_selection_raises_when_translation_fails() -> None:
    repo = AsyncMock()
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=5, language="en")
    translator = AsyncMock()
    translator.translate_batch.return_value = []
    service = build_service(repo, deck_repo, translator)

    with pytest.raises(TranslationUnavailableError):
        await service.create_card_from_selection("bank", value="банк", deck_id=5, user_id="u1")

    repo.create.assert_not_called()


def build_client(service_mock: AsyncMock) -> AsyncClient:
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_card_service] = lambda: service_mock
    app.dependency_overrides[get_current_user] = lambda: Mock(id="u1", support_language="ru")
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")  # type: ignore[arg-type]


async def test_from_selection_endpoint_delegates_and_returns_201_on_create() -> None:
    service = AsyncMock()
    service.create_card_from_selection.return_value = ({"id": 9}, True)
    client = build_client(service)

    response = await client.post(
        "/cards/from-selection",
        json={"front": "bank", "value": "банк", "sentence": "I go to the bank.", "deck_id": 5},
    )

    assert response.status_code == 201
    assert response.json() == {"id": 9}
    service.create_card_from_selection.assert_awaited_once_with(
        front="bank",
        deck_id=5,
        sentence="I go to the bank.",
        value="банк",
        translation=None,
        user_id="u1",
        support_language="ru",
    )


async def test_from_selection_endpoint_passes_translation() -> None:
    service = AsyncMock()
    service.create_card_from_selection.return_value = ({"id": 10}, True)
    client = build_client(service)

    response = await client.post(
        "/cards/from-selection",
        json={"front": "bank", "value": "банк", "translation": "банк", "deck_id": 5},
    )

    assert response.status_code == 201
    service.create_card_from_selection.assert_awaited_once_with(
        front="bank",
        deck_id=5,
        sentence=None,
        value="банк",
        translation="банк",
        user_id="u1",
        support_language="ru",
    )


async def test_from_selection_endpoint_reuse_returns_200() -> None:
    service = AsyncMock()
    service.create_card_from_selection.return_value = ({"id": 9}, False)
    client = build_client(service)

    response = await client.post("/cards/from-selection", json={"front": "bank", "value": "банк", "deck_id": 5})

    assert response.status_code == 200
    assert response.json() == {"id": 9}


async def test_from_selection_endpoint_deck_missing_returns_404() -> None:
    service = AsyncMock()
    service.create_card_from_selection.side_effect = DeckNotFoundError(99)
    client = build_client(service)

    response = await client.post("/cards/from-selection", json={"front": "bank", "value": "банк", "deck_id": 99})

    assert response.status_code == 404


async def test_from_selection_endpoint_translation_failure_returns_502() -> None:
    service = AsyncMock()
    service.create_card_from_selection.side_effect = TranslationUnavailableError("bank")
    client = build_client(service)

    response = await client.post("/cards/from-selection", json={"front": "bank", "value": "банк", "deck_id": 5})

    assert response.status_code == 502
