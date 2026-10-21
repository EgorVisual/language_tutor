from unittest.mock import Mock

from fastapi import FastAPI
from fastapi.testclient import TestClient
from core.dependecies.auth import get_current_user
from core.dependecies.cards import get_card_service
from ai_language_tutor.services.cards.utils.card_status import CardStatus

from api.v1.routes.cards import router


def build_client(service_mock: Mock) -> TestClient:
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_card_service] = lambda: service_mock
    app.dependency_overrides[get_current_user] = lambda: Mock(id="u1", support_language="ru")
    return TestClient(app)


def test_list_cards_without_status_passes_none() -> None:
    service = Mock()
    service.list_cards.return_value = []
    client = build_client(service)

    response = client.get("/cards/?deck_id=5")

    assert response.status_code == 200
    service.list_cards.assert_called_once_with("u1", 5, support_language="ru", status=None)


def test_list_cards_with_status_passes_enum() -> None:
    service = Mock()
    service.list_cards.return_value = []
    client = build_client(service)

    response = client.get("/cards/?deck_id=5&status=learning")

    assert response.status_code == 200
    service.list_cards.assert_called_once_with("u1", 5, support_language="ru", status=CardStatus.LEARNING)


def test_list_cards_with_status_without_deck() -> None:
    service = Mock()
    service.list_cards.return_value = []
    client = build_client(service)

    response = client.get("/cards/?status=new")

    assert response.status_code == 200
    service.list_cards.assert_called_once_with("u1", None, support_language="ru", status=CardStatus.NEW)


def test_list_cards_rejects_unknown_status() -> None:
    service = Mock()
    client = build_client(service)

    response = client.get("/cards/?deck_id=5&status=review")

    assert response.status_code == 422
    service.list_cards.assert_not_called()
