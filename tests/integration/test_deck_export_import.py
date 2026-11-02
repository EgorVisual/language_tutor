import json
from urllib.parse import unquote
from unittest.mock import Mock
from collections.abc import Callable

from httpx import Response
from fastapi import FastAPI
from sqlalchemy.engine import Engine
from fastapi.testclient import TestClient
from core.dependecies.cards import get_card_service
from core.dependecies.decks import get_deck_service
from ai_language_tutor.services.cards.service import CardService
from ai_language_tutor.services.decks.service import DeckService
from ai_language_tutor.services.decks.daily_goal.service import DailyGoalService
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository

from api.v1.routes.cards import router as cards_router
from api.v1.routes.decks import router as decks_router


PERSONAL_FIELDS = ("ease_factor", "interval_minutes", "repetitions", "due_at", "review_count", "lapses")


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
    deck_service = DeckService(deck_repository)
    app = FastAPI()
    app.include_router(decks_router, prefix="/api/v1")
    app.include_router(cards_router, prefix="/api/v1")
    app.dependency_overrides[get_deck_service] = lambda: deck_service
    app.dependency_overrides[get_card_service] = lambda: card_service
    return factory(app)


def _create_deck(db_engine: Engine, user_id: str = "user-1", name: str = "Deck") -> int:
    return DeckRepository(db_engine).create(user_id, name).id  # type: ignore[no-any-return]


def _create_card(db_engine: Engine, deck_id: int, front: str, back: str, **kwargs: object) -> None:
    translation = kwargs.pop("translation", None)
    if translation is not None:
        kwargs["translations"] = {"ru": translation}
    CardRepository(db_engine).create(front=front, back=back, deck_id=deck_id, **kwargs)


def _deck_file(cards: list[dict[str, object]], **overrides: object) -> bytes:
    payload: dict[str, object] = {
        "format": "language-tutor-deck",
        "version": 1,
        "exported_at": "2026-10-19T12:00:00+03:00",
        "deck": {"name": "Shared Deck"},
        "included_fields": ["front", "back"],
        "cards": cards,
    }
    payload.update(overrides)
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


def _upload(client: TestClient, deck_id: int, content: bytes, filename: str = "example.deck.json") -> Response:
    return client.post(
        f"/api/v1/decks/{deck_id}/import-deck",
        files={"file": (filename, content, "application/json")},
    )


def test_export_default_fields(db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]) -> None:
    deck_id = _create_deck(db_engine, name="TOEFL")
    _create_card(db_engine, deck_id, "abate", "уменьшаться", example="The storm abated.", translation="утихать")
    client = build_client(db_engine, auth_client_factory)

    response = client.post(f"/api/v1/decks/{deck_id}/export", json={})

    assert response.status_code == 200
    payload = json.loads(response.content)
    assert payload["format"] == "language-tutor-deck"
    assert payload["version"] == 1
    assert payload["deck"]["name"] == "TOEFL"
    card = payload["cards"][0]
    assert card["front"] == "abate"
    assert card["example"] == "The storm abated."
    assert card["translation"] == "утихать"
    assert "difficulty" not in card


def test_export_omits_personal_fields(db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]) -> None:
    deck_id = _create_deck(db_engine)
    _create_card(db_engine, deck_id, "word", "meaning")
    client = build_client(db_engine, auth_client_factory)

    response = client.post(
        f"/api/v1/decks/{deck_id}/export",
        json={"fields": ["front", "back", "example", "transcription", "part_of_speech", "translation", "difficulty"]},
    )

    payload = response.json()
    assert set(payload["cards"][0]).isdisjoint(PERSONAL_FIELDS)
    assert "daily_goal" not in payload["deck"]
    assert "id" not in payload["cards"][0]
    assert "deck_id" not in payload["cards"][0]
    assert set(payload["included_fields"]) <= {
        "front",
        "back",
        "example",
        "transcription",
        "part_of_speech",
        "translation",
        "difficulty",
    }


def test_export_only_required_fields(db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]) -> None:
    deck_id = _create_deck(db_engine)
    _create_card(db_engine, deck_id, "word", "meaning", example="Example")
    client = build_client(db_engine, auth_client_factory)

    response = client.post(f"/api/v1/decks/{deck_id}/export", json={"fields": ["front", "back"]})

    payload = response.json()
    assert payload["included_fields"] == ["front", "back"]
    assert set(payload["cards"][0]) == {"front", "back"}


def test_export_includes_difficulty_when_requested(
    db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]
) -> None:
    deck_id = _create_deck(db_engine)
    _create_card(db_engine, deck_id, "word", "meaning", difficulty=7)
    client = build_client(db_engine, auth_client_factory)

    response = client.post(f"/api/v1/decks/{deck_id}/export", json={"fields": ["front", "back", "difficulty"]})

    payload = response.json()
    assert payload["cards"][0]["difficulty"] == 7
    assert "difficulty" in payload["included_fields"]


def test_export_foreign_deck_returns_404(
    db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]
) -> None:
    foreign_deck_id = _create_deck(db_engine, user_id="other-user")
    client = build_client(db_engine, auth_client_factory)

    assert client.post(f"/api/v1/decks/{foreign_deck_id}/export", json={}).status_code == 404


def test_export_rejects_unknown_field(db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]) -> None:
    deck_id = _create_deck(db_engine)
    client = build_client(db_engine, auth_client_factory)

    response = client.post(f"/api/v1/decks/{deck_id}/export", json={"fields": ["front", "back", "user_id"]})

    assert response.status_code == 422


def test_export_cyrillic_deck_name_filename(
    db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]
) -> None:
    deck_id = _create_deck(db_engine, name="Слова TOEFL")
    client = build_client(db_engine, auth_client_factory)

    response = client.post(f"/api/v1/decks/{deck_id}/export", json={})

    disposition = response.headers["content-disposition"]
    assert "attachment" in disposition
    assert "filename*=UTF-8''" in disposition
    assert unquote(disposition.split("filename*=UTF-8''")[1]) == "Слова TOEFL.deck.json"


def test_import_deck_file_success(db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]) -> None:
    deck_id = _create_deck(db_engine)
    client = build_client(db_engine, auth_client_factory)
    content = _deck_file(
        [
            {"front": "abate", "back": "уменьшаться", "example": "The storm abated.", "translation": "утихать"},
            {"front": "keen", "back": "острый", "difficulty": 7},
        ]
    )

    response = _upload(client, deck_id, content)

    assert response.status_code == 200
    body = response.json()
    assert body["imported"] == 2
    assert body["failed"] == 0
    assert body["duplicate_skipped"] == 0
    assert body["deck_id"] == deck_id

    cards = CardRepository(db_engine).fetch_all(deck_id)
    assert len(cards) == 2
    stored = {c.front: c for c in cards}
    assert stored["abate"].translations["ru"] == "утихать"
    assert stored["keen"].difficulty == 7


def test_imported_cards_are_fresh(db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]) -> None:
    deck_id = _create_deck(db_engine)
    client = build_client(db_engine, auth_client_factory)

    _upload(client, deck_id, _deck_file([{"front": "word", "back": "meaning"}]))

    card = CardRepository(db_engine).fetch_all(deck_id)[0]
    assert card.interval_minutes == 0
    assert card.repetitions == 0
    assert card.review_count == 0
    assert card.lapses == 0
    assert card.ease_factor == 2.5


def test_import_skips_existing_duplicates(
    db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]
) -> None:
    deck_id = _create_deck(db_engine)
    _create_card(db_engine, deck_id, "Word", "existing")
    client = build_client(db_engine, auth_client_factory)
    content = _deck_file([{"front": "word", "back": "new meaning"}, {"front": "fresh", "back": "meaning"}])

    body = _upload(client, deck_id, content).json()

    assert body["imported"] == 1
    assert body["duplicate_skipped"] == 1
    assert CardRepository(db_engine).get_by_front("word", deck_id).back == "existing"


def test_import_skips_duplicates_within_file(
    db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]
) -> None:
    deck_id = _create_deck(db_engine)
    client = build_client(db_engine, auth_client_factory)
    content = _deck_file([{"front": "word", "back": "one"}, {"front": "WORD", "back": "two"}])

    body = _upload(client, deck_id, content).json()

    assert body["imported"] == 1
    assert body["duplicate_skipped"] == 1


def test_import_continues_after_card_errors(
    db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]
) -> None:
    deck_id = _create_deck(db_engine)
    client = build_client(db_engine, auth_client_factory)
    content = _deck_file(
        [
            {"front": "good", "back": "meaning"},
            {"front": "", "back": "no front"},
            {"back": "no front either"},
        ]
    )

    body = _upload(client, deck_id, content).json()

    assert body["imported"] == 1
    assert body["failed"] == 0
    assert body["error_count"] == 2
    assert len(CardRepository(db_engine).fetch_all(deck_id)) == 1


def test_import_rejects_invalid_format_and_imports_nothing(
    db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]
) -> None:
    deck_id = _create_deck(db_engine)
    client = build_client(db_engine, auth_client_factory)

    response = _upload(client, deck_id, _deck_file([], format="anki"))

    assert response.status_code == 400
    assert CardRepository(db_engine).fetch_all(deck_id) == []


def test_import_rejects_unsupported_version(
    db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]
) -> None:
    deck_id = _create_deck(db_engine)
    client = build_client(db_engine, auth_client_factory)

    assert _upload(client, deck_id, _deck_file([], version=99)).status_code == 400


def test_import_rejects_invalid_json(db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]) -> None:
    deck_id = _create_deck(db_engine)
    client = build_client(db_engine, auth_client_factory)

    assert _upload(client, deck_id, b"not json").status_code == 400


def test_import_rejects_wrong_extension(
    db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]
) -> None:
    deck_id = _create_deck(db_engine)
    client = build_client(db_engine, auth_client_factory)

    response = _upload(client, deck_id, _deck_file([]), filename="example.json")

    assert response.status_code == 400


def test_import_file_too_large(db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]) -> None:
    deck_id = _create_deck(db_engine)
    client = build_client(db_engine, auth_client_factory)

    response = _upload(client, deck_id, b"x" * (50 * 1024 * 1024 + 1))

    assert response.status_code == 400
    assert "50MB" in response.json()["detail"]


def test_import_foreign_deck_returns_404(
    db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]
) -> None:
    foreign_deck_id = _create_deck(db_engine, user_id="other-user")
    client = build_client(db_engine, auth_client_factory)

    response = _upload(client, foreign_deck_id, _deck_file([{"front": "word", "back": "meaning"}]))

    assert response.status_code == 404


def test_export_then_import_round_trip(db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]) -> None:
    source_deck_id = _create_deck(db_engine, name="Source")
    _create_card(db_engine, source_deck_id, "abate", "уменьшаться", example="The storm abated.", translation="утихать")
    target_deck_id = _create_deck(db_engine, name="Target")
    client = build_client(db_engine, auth_client_factory)

    exported = client.post(f"/api/v1/decks/{source_deck_id}/export", json={}).content
    body = _upload(client, target_deck_id, exported).json()

    assert body["imported"] == 1
    restored = CardRepository(db_engine).fetch_all(target_deck_id)[0]
    assert restored.front == "abate"
    assert restored.translations["ru"] == "утихать"
