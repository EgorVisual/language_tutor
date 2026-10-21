from fastapi import FastAPI
from sqlalchemy.engine import Engine
from fastapi.testclient import TestClient
from core.dependecies.auth import get_current_user
from core.dependecies.settings import get_user_settings_service
from ai_language_tutor.domain.models.user import User
from ai_language_tutor.services.settings.service import UserSettingsService
from ai_language_tutor.domain.repositories.user_repository import UserRepository

from api.v1.routes.settings import router as settings_router
from api.v1.routes.languages import router as languages_router


def _make_user(engine: Engine, email: str) -> User:
    user = UserRepository(engine).create(email, "hash")
    assert user is not None
    return user


def _build_client(engine: Engine, user: User) -> TestClient:
    app = FastAPI()
    app.include_router(settings_router)
    service = UserSettingsService(UserRepository(engine))
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_user_settings_service] = lambda: service
    return TestClient(app)


def test_get_settings_returns_support_language_and_languages(db_engine: Engine) -> None:
    user = _make_user(db_engine, "alice@example.com")
    client = _build_client(db_engine, user)

    response = client.get("/settings/")

    assert response.status_code == 200
    body = response.json()
    assert body["support_language"] == "ru"
    assert {item["code"] for item in body["available_languages"]} == {
        "de",
        "en",
        "es",
        "fr",
        "it",
        "ja",
        "ru",
    }


def test_patch_settings_updates_support_language(db_engine: Engine) -> None:
    user = _make_user(db_engine, "alice@example.com")
    client = _build_client(db_engine, user)

    response = client.patch("/settings/", json={"support_language": "de"})

    assert response.status_code == 200
    assert response.json()["support_language"] == "de"
    assert client.get("/settings/").json()["support_language"] == "de"


def test_patch_settings_rejects_unknown_language(db_engine: Engine) -> None:
    user = _make_user(db_engine, "alice@example.com")
    client = _build_client(db_engine, user)

    response = client.patch("/settings/", json={"support_language": "xx"})

    assert response.status_code == 422


def test_support_language_is_isolated_between_users(db_engine: Engine) -> None:
    alice = _make_user(db_engine, "alice@example.com")
    bob = _make_user(db_engine, "bob@example.com")
    repository = UserRepository(db_engine)

    repository.update_support_language(alice.id, "ja")

    assert UserSettingsService(repository).get_settings(alice.id)["support_language"] == "ja"
    assert UserSettingsService(repository).get_settings(bob.id)["support_language"] == "ru"


def test_languages_endpoint_lists_available_languages() -> None:
    app = FastAPI()
    app.include_router(languages_router)
    client = TestClient(app)

    response = client.get("/languages/")

    assert response.status_code == 200
    body = response.json()
    codes = [item["code"] for item in body["languages"]]
    assert codes == ["de", "en", "es", "fr", "it", "ja", "ru"]
    assert body["default_learning_language"] == "en"
    assert body["default_support_language"] == "ru"


def test_language_ui_endpoint_returns_strings_and_plurals() -> None:
    app = FastAPI()
    app.include_router(languages_router)
    client = TestClient(app)

    response = client.get("/languages/ru/ui/")

    assert response.status_code == 200
    body = response.json()
    assert body["code"] == "ru"
    assert "app.title" in body["strings"]
    assert "cards" in body["plurals"]


def test_language_ui_unknown_code_returns_404() -> None:
    app = FastAPI()
    app.include_router(languages_router)
    client = TestClient(app)

    assert client.get("/languages/xx/ui/").status_code == 404
