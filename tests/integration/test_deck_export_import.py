import json
from urllib.parse import unquote
from unittest.mock import Mock
from collections.abc import Callable

from httpx import Response, AsyncClient
from fastapi import FastAPI
from core.dependecies.cards import get_card_service
from core.dependecies.decks import get_deck_service
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from ai_language_tutor.services.cards.service import CardService
from ai_language_tutor.services.decks.service import DeckService
from ai_language_tutor.services.gamification.service import GamificationService
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository

from api.v1.routes.cards import router as cards_router
from api.v1.routes.decks import router as decks_router


PERSONAL_FIELDS = ("ease_factor", "interval_minutes", "repetitions", "due_at", "review_count", "lapses")


def build_client(session: AsyncSession, async_client_factory: Callable[[FastAPI], AsyncClient]) -> AsyncClient:
    card_repository = CardRepository(session)
    deck_repository = DeckRepository(session)
    gamification_service = GamificationService(session)
    card_service = CardService(
        repository=card_repository,
        deck_repository=deck_repository,
        translator=Mock(),
        gamification_service=gamification_service,
    )
    deck_service = DeckService(deck_repository)
    app = FastAPI()
    app.include_router(decks_router, prefix="/api/v1")
    app.include_router(cards_router, prefix="/api/v1")
    app.dependency_overrides[get_deck_service] = lambda: deck_service
    app.dependency_overrides[get_card_service] = lambda: card_service
    return async_client_factory(app)


async def _create_deck(session: AsyncSession, user_id: str = "user-1", name: str = "Deck") -> int:
    deck = await DeckRepository(session).create(user_id, name)
    return deck.id  # type: ignore[no-any-return]


async def _create_card(session: AsyncSession, deck_id: int, front: str, back: str, **kwargs: object) -> None:
    translation = kwargs.pop("translation", None)
    if translation is not None:
        kwargs["translations"] = {"ru": translation}
    await CardRepository(session).create(front=front, back=back, deck_id=deck_id, **kwargs)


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


async def _upload(client: AsyncClient, deck_id: int, content: bytes, filename: str = "example.deck.json") -> Response:
    return await client.post(
        f"/api/v1/decks/{deck_id}/import-deck",
        files={"file": (filename, content, "application/json")},
    )


async def test_export_default_fields(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session, name="TOEFL")
        await _create_card(session, deck_id, "abate", "уменьшаться", example="The storm abated.", translation="утихать")
        client = build_client(session, async_client_factory)

        response = await client.post(f"/api/v1/decks/{deck_id}/export", json={})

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


async def test_export_omits_personal_fields(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        await _create_card(session, deck_id, "word", "meaning")
        client = build_client(session, async_client_factory)

        response = await client.post(
            f"/api/v1/decks/{deck_id}/export",
            json={"fields": ["front", "back", "example", "transcription", "part_of_speech", "translation"]},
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
        }


async def test_export_only_required_fields(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        await _create_card(session, deck_id, "word", "meaning", example="Example")
        client = build_client(session, async_client_factory)

        response = await client.post(f"/api/v1/decks/{deck_id}/export", json={"fields": ["front", "back"]})

        payload = response.json()
        assert payload["included_fields"] == ["front", "back"]
        assert set(payload["cards"][0]) == {"front", "back"}


async def test_export_rejects_difficulty_field(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        await _create_card(session, deck_id, "word", "meaning")
        client = build_client(session, async_client_factory)

        response = await client.post(
            f"/api/v1/decks/{deck_id}/export", json={"fields": ["front", "back", "difficulty"]}
        )

        assert response.status_code == 422


async def test_export_foreign_deck_returns_404(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        foreign_deck_id = await _create_deck(session, user_id="other-user")
        client = build_client(session, async_client_factory)

        assert (await client.post(f"/api/v1/decks/{foreign_deck_id}/export", json={})).status_code == 404


async def test_export_rejects_unknown_field(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        client = build_client(session, async_client_factory)

        response = await client.post(f"/api/v1/decks/{deck_id}/export", json={"fields": ["front", "back", "user_id"]})

        assert response.status_code == 422


async def test_export_cyrillic_deck_name_filename(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session, name="Слова TOEFL")
        client = build_client(session, async_client_factory)

        response = await client.post(f"/api/v1/decks/{deck_id}/export", json={})

        disposition = response.headers["content-disposition"]
        assert "attachment" in disposition
        assert "filename*=UTF-8''" in disposition
        assert unquote(disposition.split("filename*=UTF-8''")[1]) == "Слова TOEFL.deck.json"


async def test_import_deck_file_success(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        client = build_client(session, async_client_factory)
        content = _deck_file(
            [
                {"front": "abate", "back": "уменьшаться", "example": "The storm abated.", "translation": "утихать"},
                {"front": "keen", "back": "острый", "difficulty": 7},
            ]
        )

        response = await _upload(client, deck_id, content)

        assert response.status_code == 200
        body = response.json()
        assert body["imported"] == 2
        assert body["failed"] == 0
        assert body["duplicate_skipped"] == 0
        assert body["deck_id"] == deck_id

        cards = await CardRepository(session).fetch_all(deck_id)
        assert len(cards) == 2
        stored = {c.front: c for c in cards}
        assert stored["abate"].translations["ru"] == "утихать"
        assert stored["keen"].back == "острый"


async def test_imported_cards_are_fresh(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        client = build_client(session, async_client_factory)

        await _upload(client, deck_id, _deck_file([{"front": "word", "back": "meaning"}]))

        card = (await CardRepository(session).fetch_all(deck_id))[0]
        assert card.interval_minutes == 0
        assert card.repetitions == 0
        assert card.review_count == 0
        assert card.lapses == 0
        assert card.ease_factor == 2.5


async def test_import_skips_existing_duplicates(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        await _create_card(session, deck_id, "Word", "existing")
        client = build_client(session, async_client_factory)
        content = _deck_file([{"front": "word", "back": "existing"}, {"front": "fresh", "back": "meaning"}])

        body = (await _upload(client, deck_id, content)).json()

        assert body["imported"] == 1
        assert body["duplicate_skipped"] == 1
        assert (await CardRepository(session).get_by_front("word", deck_id)).back == "existing"


async def test_import_allows_same_front_with_different_back(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        client = build_client(session, async_client_factory)
        content = _deck_file([{"front": "bank", "back": "банк"}, {"front": "bank", "back": "берег"}])

        body = (await _upload(client, deck_id, content)).json()

        assert body["imported"] == 2
        assert body["duplicate_skipped"] == 0


async def test_import_skips_duplicates_within_file(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        client = build_client(session, async_client_factory)
        content = _deck_file([{"front": "word", "back": "one"}, {"front": "WORD", "back": "one"}])

        body = (await _upload(client, deck_id, content)).json()

        assert body["imported"] == 1
        assert body["duplicate_skipped"] == 1


async def test_import_continues_after_card_errors(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        client = build_client(session, async_client_factory)
        content = _deck_file(
            [
                {"front": "good", "back": "meaning"},
                {"front": "", "back": "no front"},
                {"back": "no front either"},
            ]
        )

        body = (await _upload(client, deck_id, content)).json()

        assert body["imported"] == 1
        assert body["failed"] == 0
        assert body["error_count"] == 2
        assert len(await CardRepository(session).fetch_all(deck_id)) == 1


async def test_import_rejects_invalid_format_and_imports_nothing(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        client = build_client(session, async_client_factory)

        response = await _upload(client, deck_id, _deck_file([], format="anki"))

        assert response.status_code == 400
        assert await CardRepository(session).fetch_all(deck_id) == []


async def test_import_rejects_unsupported_version(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        client = build_client(session, async_client_factory)

        assert (await _upload(client, deck_id, _deck_file([], version=99))).status_code == 400


async def test_import_rejects_invalid_json(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        client = build_client(session, async_client_factory)

        assert (await _upload(client, deck_id, b"not json")).status_code == 400


async def test_import_rejects_wrong_extension(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        client = build_client(session, async_client_factory)

        response = await _upload(client, deck_id, _deck_file([]), filename="example.json")

        assert response.status_code == 400


async def test_import_file_too_large(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        client = build_client(session, async_client_factory)

        response = await _upload(client, deck_id, b"x" * (50 * 1024 * 1024 + 1))

        assert response.status_code == 400
        assert "50MB" in response.json()["detail"]


async def test_import_foreign_deck_returns_404(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        foreign_deck_id = await _create_deck(session, user_id="other-user")
        client = build_client(session, async_client_factory)

        response = await _upload(client, foreign_deck_id, _deck_file([{"front": "word", "back": "meaning"}]))

        assert response.status_code == 404


async def test_export_then_import_round_trip(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        source_deck_id = await _create_deck(session, name="Source")
        await _create_card(
            session, source_deck_id, "abate", "уменьшаться", example="The storm abated.", translation="утихать"
        )
        target_deck_id = await _create_deck(session, name="Target")
        client = build_client(session, async_client_factory)

        exported = (await client.post(f"/api/v1/decks/{source_deck_id}/export", json={})).content
        body = (await _upload(client, target_deck_id, exported)).json()

        assert body["imported"] == 1
        restored = (await CardRepository(session).fetch_all(target_deck_id))[0]
        assert restored.front == "abate"
        assert restored.translations["ru"] == "утихать"
