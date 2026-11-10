from datetime import datetime, timezone
from unittest.mock import Mock, AsyncMock

from httpx import AsyncClient, ASGITransport
from fastapi import FastAPI
from core.dependecies.auth import get_current_user
from core.dependecies.cards import get_card_service
from ai_language_tutor.services.cards.service import CardService

from api.v1.routes.cards import router


def make_card(
    card_id: int,
    difficulty: int | None = 5,
    repetitions: int = 0,
    interval_minutes: int = 0,
    review_count: int = 0,
    lapses: int = 0,
) -> Mock:
    card = Mock()
    card.id = card_id
    card.front = f"front{card_id}"
    card.back = f"back{card_id}"
    card.translations = {}
    card.example = None
    card.transcription = None
    card.part_of_speech = None
    card.deck_id = 5
    card.ease_factor = 2.5
    card.review_count = review_count
    card.lapses = lapses
    card.difficulty = difficulty
    card.repetitions = repetitions
    card.interval_minutes = interval_minutes
    card.due_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    card.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return card


def build_service(repo: AsyncMock) -> CardService:
    return CardService(repository=repo, deck_repository=AsyncMock())


def call_ids(result: list[dict]) -> list[int]:
    return [c["id"] for c in result]


async def test_build_session_splits_new_and_learning() -> None:
    repo = AsyncMock()
    repo.get_due_new.return_value = [make_card(i) for i in (1, 2, 3, 4)]
    repo.get_due_learning.return_value = [make_card(i, repetitions=1, interval_minutes=1440) for i in range(10, 26)]
    repo.get_any.return_value = []
    service = build_service(repo)

    result = await service.build_session(deck_id=5, user_id="u1", limit=20, new_pct=20)

    assert len(result) == 20
    repo.get_due_new.assert_awaited_once()
    assert repo.get_due_new.call_args.args[1] == 4
    repo.get_due_learning.assert_awaited_once()
    assert repo.get_due_learning.call_args.args[1] == 16
    assert call_ids(result)[:4] == [1, 2, 3, 4]


async def test_build_session_new_pct_zero_means_all_learning() -> None:
    repo = AsyncMock()
    repo.get_due_new.return_value = []
    repo.get_due_learning.return_value = [make_card(i, repetitions=1) for i in range(2, 17)]
    service = build_service(repo)

    result = await service.build_session(deck_id=5, user_id="u1", limit=15, new_pct=0)

    assert len(result) == 15
    assert repo.get_due_new.call_args.args[1] == 0
    assert repo.get_due_learning.call_args.args[1] == 15


async def test_build_session_new_pct_100_means_all_new() -> None:
    repo = AsyncMock()
    repo.get_due_new.return_value = [make_card(i) for i in range(1, 21)]
    repo.get_due_learning.return_value = []
    service = build_service(repo)

    result = await service.build_session(deck_id=5, user_id="u1", limit=20, new_pct=100)

    assert len(result) == 20
    assert repo.get_due_new.call_args.args[1] == 20
    assert repo.get_due_learning.call_args.args[1] == 0


async def test_build_session_fills_shortfall_via_any_reserve() -> None:
    repo = AsyncMock()
    repo.get_due_new.return_value = [make_card(1)]
    repo.get_due_learning.side_effect = [
        [make_card(i, repetitions=1) for i in range(10, 15)],
        [],
    ]
    repo.get_any.return_value = [make_card(i) for i in range(20, 34)]
    service = build_service(repo)

    result = await service.build_session(deck_id=5, user_id="u1", limit=20, new_pct=20)

    assert len(result) == 20
    assert repo.get_due_new.call_count == 1
    assert repo.get_due_learning.call_count == 2
    any_call = repo.get_any.call_args_list[0]
    assert any_call.args[1] == 14
    assert set(any_call.kwargs["exclude_ids"]) == {1, *range(10, 15)}
    assert len(set(call_ids(result))) == 20


async def test_build_session_tops_up_with_get_any() -> None:
    repo = AsyncMock()
    repo.get_due_new.return_value = [make_card(i) for i in range(1, 5)]
    repo.get_due_learning.side_effect = [
        [make_card(i, repetitions=1) for i in range(10, 15)],
        [],
    ]
    repo.get_any.return_value = [make_card(i, repetitions=1) for i in range(30, 36)]
    service = build_service(repo)

    result = await service.build_session(deck_id=5, user_id="u1", limit=20, new_pct=20)

    assert len(result) == 15
    any_call = repo.get_any.call_args_list[0]
    assert any_call.args[1] == 11
    assert len(any_call.kwargs["exclude_ids"]) == 9


async def test_build_session_empty_when_no_cards() -> None:
    repo = AsyncMock()
    repo.get_due_new.return_value = []
    repo.get_due_learning.return_value = []
    repo.get_any.return_value = []
    service = build_service(repo)

    assert await service.build_session(deck_id=5, user_id="u1", limit=20, new_pct=20) == []


async def test_build_session_passes_difficulty_focus_to_repository() -> None:
    repo = AsyncMock()
    repo.get_due_new.return_value = [make_card(1, difficulty=9)]
    repo.get_due_learning.return_value = [make_card(2, difficulty=5, repetitions=4, interval_minutes=100)]
    service = build_service(repo)

    await service.build_session(deck_id=5, user_id="u1", limit=3, new_pct=34, difficulty_focus="hard")

    assert repo.get_due_new.call_args.kwargs["difficulty_focus"] == "hard"
    assert repo.get_due_learning.call_args.kwargs["difficulty_focus"] == "hard"


async def test_build_session_hard_focus_orders_same_difficulty_by_again_percent() -> None:
    repo = AsyncMock()
    repo.get_due_new.return_value = []
    high_again = make_card(10, difficulty=9, repetitions=1, interval_minutes=1440, review_count=5, lapses=3)
    low_again = make_card(11, difficulty=9, repetitions=1, interval_minutes=1440, review_count=5, lapses=1)
    repo.get_due_learning.return_value = [low_again, high_again]
    service = build_service(repo)

    result = await service.build_session(deck_id=5, user_id="u1", limit=2, new_pct=0, difficulty_focus="hard")

    assert call_ids(result) == [10, 11]


async def test_build_session_any_focus_keeps_order() -> None:
    repo = AsyncMock()
    repo.get_due_new.return_value = []
    high_again = make_card(10, difficulty=9, repetitions=1, interval_minutes=1440, review_count=5, lapses=3)
    low_again = make_card(11, difficulty=9, repetitions=1, interval_minutes=1440, review_count=5, lapses=1)
    repo.get_due_learning.return_value = [high_again, low_again]
    service = build_service(repo)

    result = await service.build_session(deck_id=5, user_id="u1", limit=2, new_pct=0, difficulty_focus="any")

    assert call_ids(result) == [10, 11]


def build_client(service_mock: AsyncMock) -> AsyncClient:
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_card_service] = lambda: service_mock
    app.dependency_overrides[get_current_user] = lambda: Mock(id="u1", support_language="ru")
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")  # type: ignore[arg-type]


async def test_session_endpoint_delegates_with_defaults() -> None:
    service = AsyncMock()
    service.build_session.return_value = []
    client = build_client(service)

    response = await client.get("/cards/session?deck_id=5")

    assert response.status_code == 200
    service.build_session.assert_awaited_once_with(5, "u1", 20, 20, "any", support_language="ru")


async def test_session_endpoint_passes_settings() -> None:
    service = AsyncMock()
    service.build_session.return_value = []
    client = build_client(service)

    response = await client.get("/cards/session?deck_id=5&limit=50&new_pct=100")

    assert response.status_code == 200
    service.build_session.assert_awaited_once_with(5, "u1", 50, 100, "any", support_language="ru")


async def test_session_endpoint_clamps_limit_range() -> None:
    service = AsyncMock()
    service.build_session.return_value = []
    client = build_client(service)

    response = await client.get("/cards/session?deck_id=5&limit=999")

    assert response.status_code == 200
    service.build_session.assert_awaited_once_with(5, "u1", 50, 20, "any", support_language="ru")


async def test_session_endpoint_passes_difficulty_focus() -> None:
    service = AsyncMock()
    service.build_session.return_value = []
    client = build_client(service)

    response = await client.get("/cards/session?deck_id=5&difficulty_focus=hard")

    assert response.status_code == 200
    service.build_session.assert_awaited_once_with(5, "u1", 20, 20, "hard", support_language="ru")


async def test_session_endpoint_rejects_unknown_difficulty_focus() -> None:
    service = AsyncMock()
    client = build_client(service)

    response = await client.get("/cards/session?deck_id=5&difficulty_focus=extreme")

    assert response.status_code == 422
    service.build_session.assert_not_called()
