from httpx import AsyncClient, ASGITransport
import pytest
from fastapi import FastAPI
from core.config import SETTINGS
from core.dependecies.auth import get_auth_service
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from ai_language_tutor.services.auth.service import (
    AuthService,
    InvalidCredentialsError,
    EmailAlreadyRegisteredError,
)
from ai_language_tutor.domain.repositories.user_repository import UserRepository
from ai_language_tutor.domain.repositories.session_repository import SessionRepository

from api.v1.routes.auth import router as auth_router


def build_service(session: AsyncSession) -> AuthService:
    return AuthService(UserRepository(session), SessionRepository(session))


def build_client(session: AsyncSession) -> AsyncClient:
    app = FastAPI()
    app.include_router(auth_router, prefix="/auth")
    service = build_service(session)
    app.dependency_overrides[get_auth_service] = lambda: service
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")  # type: ignore[arg-type]


async def test_register_creates_user_and_session(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        service = build_service(session)

        user, token = await service.register("Alice@Example.com", "secret123", None)

        assert user.email == "alice@example.com"
        assert token
        current = await service.get_current_user(token)
        assert current is not None
        assert current.id == user.id


async def test_register_duplicate_email_raises(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        service = build_service(session)
        await service.register("alice@example.com", "secret123", None)

        with pytest.raises(EmailAlreadyRegisteredError):
            await service.register("alice@example.com", "another-pass", None)


async def test_login_with_wrong_password_raises(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        service = build_service(session)
        await service.register("alice@example.com", "secret123", None)

        with pytest.raises(InvalidCredentialsError):
            await service.login("alice@example.com", "wrong-password", None)


async def test_login_success_then_logout_invalidates_session(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        service = build_service(session)
        await service.register("alice@example.com", "secret123", None)

        user, token = await service.login("alice@example.com", "secret123", None)
        assert await service.get_current_user(token) is not None

        await service.logout(token)

        assert await service.get_current_user(token) is None
        assert user.email == "alice@example.com"


async def test_get_current_user_rejects_unknown_token(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        service = build_service(session)

        assert await service.get_current_user("not-a-real-token") is None
        assert await service.get_current_user("") is None


async def test_me_without_session_returns_401(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        client = build_client(session)

        response = await client.get("/auth/me")

        assert response.status_code == 401


async def test_register_login_logout_flow_via_api(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        client = build_client(session)

        registered = await client.post("/auth/register", json={"email": "bob@example.com", "password": "secret123"})
        assert registered.status_code == 201
        assert registered.json()["email"] == "bob@example.com"
        assert SETTINGS.SESSION_COOKIE_NAME in registered.cookies

        me = await client.get("/auth/me")
        assert me.status_code == 200
        assert me.json()["email"] == "bob@example.com"

        logged_out = await client.post("/auth/logout")
        assert logged_out.status_code == 200

        assert (await client.get("/auth/me")).status_code == 401


async def test_register_duplicate_via_api_returns_409(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        client = build_client(session)
        await client.post("/auth/register", json={"email": "dup@example.com", "password": "secret123"})

        second = await client.post("/auth/register", json={"email": "dup@example.com", "password": "secret123"})

        assert second.status_code == 409


async def test_login_invalid_via_api_returns_401(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        client = build_client(session)
        await client.post("/auth/register", json={"email": "carol@example.com", "password": "secret123"})

        response = await client.post("/auth/login", json={"email": "carol@example.com", "password": "nope"})

        assert response.status_code == 401


async def test_register_short_password_returns_422(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        client = build_client(session)

        response = await client.post("/auth/register", json={"email": "short@example.com", "password": "123"})

        assert response.status_code == 422


async def test_register_with_admin_email_sets_is_admin(
    session_maker: async_sessionmaker[AsyncSession], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(SETTINGS, "ADMIN_EMAILS", "admin@example.com, other@example.com")
    async with session_maker() as session:
        service = build_service(session)

        user, _ = await service.register("Admin@Example.com", "secret123", None)

        assert user.is_admin is True


async def test_register_with_non_admin_email_keeps_is_admin_false(
    session_maker: async_sessionmaker[AsyncSession], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(SETTINGS, "ADMIN_EMAILS", "admin@example.com")
    async with session_maker() as session:
        service = build_service(session)

        user, _ = await service.register("user@example.com", "secret123", None)

        assert user.is_admin is False


async def test_login_restores_admin_flag(
    session_maker: async_sessionmaker[AsyncSession], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(SETTINGS, "ADMIN_EMAILS", "admin@example.com")
    async with session_maker() as session:
        service = build_service(session)
        await service.register("admin@example.com", "secret123", None)

        users = UserRepository(session)
        registered = await users.get_by_email("admin@example.com")
        assert registered is not None
        await users.set_is_admin(registered.id, is_admin=False)

        user, _ = await service.login("admin@example.com", "secret123", None)

        assert user.is_admin is True


async def test_me_returns_is_admin(
    session_maker: async_sessionmaker[AsyncSession], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(SETTINGS, "ADMIN_EMAILS", "admin@example.com")
    async with session_maker() as session:
        client = build_client(session)

        registered = await client.post("/auth/register", json={"email": "admin@example.com", "password": "secret123"})
        assert registered.status_code == 201
        assert registered.json()["is_admin"] is True

        me = await client.get("/auth/me")
        assert me.status_code == 200
        assert me.json()["is_admin"] is True
