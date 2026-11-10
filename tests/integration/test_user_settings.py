from httpx import AsyncClient, ASGITransport
from fastapi import FastAPI
from fastapi.testclient import TestClient
from core.dependecies.auth import get_current_user
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from core.dependecies.settings import get_user_settings_service
from ai_language_tutor.domain.user import User
from ai_language_tutor.services.settings.service import UserSettingsService
from ai_language_tutor.domain.repositories.user_repository import UserRepository

from api.v1.routes.settings import router as settings_router
from api.v1.routes.languages import router as languages_router


async def _make_user(session: AsyncSession, email: str) -> User:
    user = await UserRepository(session).create(email, "hash")
    assert user is not None
    return user


def _build_client(session: AsyncSession, user: User) -> AsyncClient:
    app = FastAPI()
    app.include_router(settings_router)
    service = UserSettingsService(UserRepository(session))
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_user_settings_service] = lambda: service
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")  # type: ignore[arg-type]


async def test_get_settings_returns_support_language_and_languages(
    session_maker: async_sessionmaker[AsyncSession],
) -> None:
    async with session_maker() as session:
        user = await _make_user(session, "alice@example.com")
        client = _build_client(session, user)

        response = await client.get("/settings/")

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


async def test_patch_settings_updates_support_language(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        user = await _make_user(session, "alice@example.com")
        client = _build_client(session, user)

        response = await client.patch("/settings/", json={"support_language": "de"})

        assert response.status_code == 200
        assert response.json()["support_language"] == "de"
        assert (await client.get("/settings/")).json()["support_language"] == "de"


async def test_patch_settings_rejects_unknown_language(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        user = await _make_user(session, "alice@example.com")
        client = _build_client(session, user)

        response = await client.patch("/settings/", json={"support_language": "xx"})

        assert response.status_code == 422


async def test_support_language_is_isolated_between_users(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        alice = await _make_user(session, "alice@example.com")
        bob = await _make_user(session, "bob@example.com")
        repository = UserRepository(session)

        await repository.update_support_language(alice.id, "ja")

        assert (await UserSettingsService(repository).get_settings(alice.id))["support_language"] == "ja"
        assert (await UserSettingsService(repository).get_settings(bob.id))["support_language"] == "ru"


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
