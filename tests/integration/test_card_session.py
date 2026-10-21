from datetime import datetime, timezone
from unittest.mock import Mock

from fastapi import FastAPI
from fastapi.testclient import TestClient
from core.dependecies.auth import get_current_user
from core.dependecies.cards import get_card_service
from ai_language_tutor.services.cards.service import CardService

from api.v1.routes.cards import router


def make_card(
    card_id: int,
    difficulty: int | None = 5,
    repetitions: int = 0,
    interval_minutes: int = 0,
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
    card.review_count = 0
    card.lapses = 0
    card.difficulty = difficulty
    card.repetitions = repetitions
    card.interval_minutes = interval_minutes
    card.due_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    card.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return card


def build_service(repo: Mock) -> CardService:
    return CardService(repository=repo, deck_repository=Mock())


def call_ids(result: list[dict]) -> list[int]:
    return [c["id"] for c in result]


def test_build_session_applies_category_quotas() -> None:
    repo = Mock()
    repo.get_due_new.return_value = [make_card(i) for i in (1, 2)]
    repo.get_due_learning.return_value = [make_card(i) for i in range(10, 16)]
    repo.get_due_review.return_value = [make_card(i) for i in range(20, 32)]
    service = build_service(repo)

    result = service.build_session(deck_id=5, user_id="u1", limit=20, new_pct=10, learning_pct=30)

    assert len(result) == 20
    repo.get_due_new.assert_called_once()
    assert repo.get_due_new.call_args.args[1] == 2
    repo.get_due_learning.assert_called_once()
    assert repo.get_due_learning.call_args.args[1] == 6
    repo.get_due_review.assert_called_once()
    assert repo.get_due_review.call_args.args[1] == 12
    assert call_ids(result)[:2] == [1, 2]
    assert call_ids(result)[2:8] == list(range(10, 16))


def test_build_session_review_count_is_remainder() -> None:
    repo = Mock()
    repo.get_due_new.return_value = [make_card(1)]
    repo.get_due_learning.return_value = [make_card(i) for i in range(2, 6)]
    repo.get_due_review.return_value = [make_card(i) for i in range(6, 16)]
    service = build_service(repo)

    result = service.build_session(deck_id=5, user_id="u1", limit=15, new_pct=10, learning_pct=30)

    assert len(result) == 15
    assert repo.get_due_new.call_args.args[1] == 1
    assert repo.get_due_learning.call_args.args[1] == 4
    assert repo.get_due_review.call_args.args[1] == 10
    assert len(set(call_ids(result))) == 15


def test_build_session_fills_shortfall_from_learning_reserve() -> None:
    repo = Mock()
    repo.get_due_new.return_value = [make_card(1)]
    repo.get_due_learning.side_effect = [
        [make_card(i) for i in range(10, 15)],
        [make_card(i) for i in range(20, 22)],
    ]
    repo.get_due_review.return_value = [make_card(i) for i in range(30, 42)]
    service = build_service(repo)

    result = service.build_session(deck_id=5, user_id="u1", limit=20, new_pct=10, learning_pct=30)

    assert len(result) == 20
    assert repo.get_due_learning.call_count == 2
    assert repo.get_due_review.call_count == 1
    second_call = repo.get_due_learning.call_args_list[1]
    assert second_call.args[1] == 2
    assert set(second_call.kwargs["exclude_ids"]) == {1, *range(10, 15), *range(30, 42)}
    assert len(set(call_ids(result))) == 20


def test_build_session_fills_shortfall_from_review_when_learning_exhausted() -> None:
    repo = Mock()
    repo.get_due_new.return_value = [make_card(i) for i in range(1, 4)]
    repo.get_due_learning.side_effect = [
        [make_card(i) for i in range(10, 12)],
        [],
    ]
    repo.get_due_review.side_effect = [
        [make_card(i) for i in range(20, 24)],
        [make_card(i) for i in range(30, 35)],
    ]
    repo.get_any.return_value = []
    service = build_service(repo)

    result = service.build_session(deck_id=5, user_id="u1", limit=20, new_pct=40, learning_pct=40)

    assert len(result) == 14
    assert repo.get_due_learning.call_count == 2
    assert repo.get_due_review.call_count == 2
    second_review = repo.get_due_review.call_args_list[1]
    assert second_review.args[1] == 11
    assert repo.get_due_new.call_count == 1
    any_call = repo.get_any.call_args_list[0]
    assert any_call.args[1] == 6
    assert len(any_call.kwargs["exclude_ids"]) == 14


def test_build_session_single_category_100_percent() -> None:
    repo = Mock()
    repo.get_due_new.return_value = [make_card(i) for i in range(1, 21)]
    repo.get_due_learning.return_value = []
    repo.get_due_review.return_value = []
    service = build_service(repo)

    result = service.build_session(deck_id=5, user_id="u1", limit=20, new_pct=100, learning_pct=0)

    assert len(result) == 20
    assert repo.get_due_new.call_args.args[1] == 20
    assert repo.get_due_learning.call_args.args[1] == 0
    assert repo.get_due_review.call_args.args[1] == 0


def test_build_session_empty_when_no_cards() -> None:
    repo = Mock()
    repo.get_due_new.return_value = []
    repo.get_due_learning.return_value = []
    repo.get_due_review.return_value = []
    repo.get_any.return_value = []
    service = build_service(repo)

    assert service.build_session(deck_id=5, user_id="u1", limit=20, new_pct=10, learning_pct=30) == []


def test_build_session_tops_up_with_undue_cards() -> None:
    repo = Mock()
    repo.get_due_new.return_value = [make_card(i) for i in range(1, 4)]
    repo.get_due_learning.side_effect = [
        [make_card(i) for i in range(10, 15)],
        [],
    ]
    repo.get_due_review.side_effect = [
        [make_card(i) for i in range(20, 23)],
        [],
    ]
    repo.get_any.return_value = [make_card(i) for i in range(30, 39)]
    service = build_service(repo)

    result = service.build_session(deck_id=5, user_id="u1", limit=20, new_pct=40, learning_pct=40)

    assert len(result) == 20
    any_call = repo.get_any.call_args_list[0]
    assert any_call.args[1] == 9
    assert len(any_call.kwargs["exclude_ids"]) == 11


def test_build_session_tops_up_all_new_deck() -> None:
    repo = Mock()
    repo.get_due_new.return_value = [make_card(i) for i in range(1, 3)]
    repo.get_due_learning.return_value = []
    repo.get_due_review.return_value = []
    repo.get_any.return_value = [make_card(i) for i in range(100, 118)]
    service = build_service(repo)

    result = service.build_session(deck_id=5, user_id="u1", limit=20, new_pct=10, learning_pct=30)

    assert len(result) == 20
    any_call = repo.get_any.call_args_list[0]
    assert any_call.args[1] == 18
    assert repo.get_due_new.call_count == 1


def build_client(service_mock: Mock) -> TestClient:
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_card_service] = lambda: service_mock
    app.dependency_overrides[get_current_user] = lambda: Mock(id="u1", support_language="ru")
    return TestClient(app)


def test_session_endpoint_delegates_with_defaults() -> None:
    service = Mock()
    service.build_session.return_value = []
    client = build_client(service)

    response = client.get("/cards/session?deck_id=5")

    assert response.status_code == 200
    service.build_session.assert_called_once_with(5, "u1", 20, 10, 30, "any", support_language="ru")


def test_session_endpoint_passes_settings() -> None:
    service = Mock()
    service.build_session.return_value = []
    client = build_client(service)

    response = client.get("/cards/session?deck_id=5&limit=50&new_pct=100&learning_pct=0")

    assert response.status_code == 200
    service.build_session.assert_called_once_with(5, "u1", 50, 100, 0, "any", support_language="ru")


def test_session_endpoint_clamps_limit_range() -> None:
    service = Mock()
    service.build_session.return_value = []
    client = build_client(service)

    response = client.get("/cards/session?deck_id=5&limit=999")

    assert response.status_code == 200
    service.build_session.assert_called_once_with(5, "u1", 50, 10, 30, "any", support_language="ru")


def test_session_endpoint_passes_difficulty_focus() -> None:
    service = Mock()
    service.build_session.return_value = []
    client = build_client(service)

    response = client.get("/cards/session?deck_id=5&difficulty_focus=hard")

    assert response.status_code == 200
    service.build_session.assert_called_once_with(5, "u1", 20, 10, 30, "hard", support_language="ru")


def test_session_endpoint_rejects_unknown_difficulty_focus() -> None:
    service = Mock()
    client = build_client(service)

    response = client.get("/cards/session?deck_id=5&difficulty_focus=extreme")

    assert response.status_code == 422
    service.build_session.assert_not_called()


def test_build_session_passes_difficulty_focus_to_repository() -> None:
    repo = Mock()
    repo.get_due_new.return_value = [make_card(1, difficulty=9)]
    repo.get_due_learning.return_value = [make_card(2, difficulty=5, interval_minutes=10)]
    repo.get_due_review.return_value = [make_card(3, difficulty=2, repetitions=4)]
    service = build_service(repo)

    service.build_session(deck_id=5, user_id="u1", limit=3, new_pct=34, learning_pct=33, difficulty_focus="hard")

    assert repo.get_due_new.call_args.kwargs["difficulty_focus"] == "hard"
    assert repo.get_due_learning.call_args.kwargs["difficulty_focus"] == "hard"
    assert repo.get_due_review.call_args.kwargs["difficulty_focus"] == "hard"


def test_session_endpoint_rejects_new_plus_learning_over_100() -> None:
    service = Mock()
    client = build_client(service)

    response = client.get("/cards/session?deck_id=5&new_pct=70&learning_pct=70")

    assert response.status_code == 422
    service.build_session.assert_not_called()