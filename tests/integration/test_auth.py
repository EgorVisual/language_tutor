import pytest
from fastapi import FastAPI
from core.config import SETTINGS
from sqlalchemy.engine import Engine
from fastapi.testclient import TestClient
from core.dependecies.auth import get_auth_service
from ai_language_tutor.services.auth.service import (
    AuthService,
    InvalidCredentialsError,
    EmailAlreadyRegisteredError,
)
from ai_language_tutor.domain.repositories.user_repository import UserRepository
from ai_language_tutor.domain.repositories.session_repository import SessionRepository

from api.v1.routes.auth import router as auth_router


def build_service(db_engine: Engine) -> AuthService:
    return AuthService(UserRepository(db_engine), SessionRepository(db_engine))


def build_client(db_engine: Engine) -> TestClient:
    app = FastAPI()
    app.include_router(auth_router, prefix="/auth")
    service = build_service(db_engine)
    app.dependency_overrides[get_auth_service] = lambda: service
    return TestClient(app)


def test_register_creates_user_and_session(db_engine: Engine) -> None:
    service = build_service(db_engine)

    user, token = service.register("Alice@Example.com", "secret123", None)

    assert user.email == "alice@example.com"
    assert token
    current = service.get_current_user(token)
    assert current is not None
    assert current.id == user.id


def test_register_duplicate_email_raises(db_engine: Engine) -> None:
    service = build_service(db_engine)
    service.register("alice@example.com", "secret123", None)

    with pytest.raises(EmailAlreadyRegisteredError):
        service.register("alice@example.com", "another-pass", None)


def test_login_with_wrong_password_raises(db_engine: Engine) -> None:
    service = build_service(db_engine)
    service.register("alice@example.com", "secret123", None)

    with pytest.raises(InvalidCredentialsError):
        service.login("alice@example.com", "wrong-password", None)


def test_login_success_then_logout_invalidates_session(db_engine: Engine) -> None:
    service = build_service(db_engine)
    service.register("alice@example.com", "secret123", None)

    user, token = service.login("alice@example.com", "secret123", None)
    assert service.get_current_user(token) is not None

    service.logout(token)

    assert service.get_current_user(token) is None
    assert user.email == "alice@example.com"


def test_get_current_user_rejects_unknown_token(db_engine: Engine) -> None:
    service = build_service(db_engine)

    assert service.get_current_user("not-a-real-token") is None
    assert service.get_current_user("") is None


def test_me_without_session_returns_401(db_engine: Engine) -> None:
    client = build_client(db_engine)

    response = client.get("/auth/me")

    assert response.status_code == 401


def test_register_login_logout_flow_via_api(db_engine: Engine) -> None:
    client = build_client(db_engine)

    registered = client.post("/auth/register", json={"email": "bob@example.com", "password": "secret123"})
    assert registered.status_code == 201
    assert registered.json()["email"] == "bob@example.com"
    assert SETTINGS.SESSION_COOKIE_NAME in registered.cookies

    me = client.get("/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == "bob@example.com"

    logged_out = client.post("/auth/logout")
    assert logged_out.status_code == 200

    assert client.get("/auth/me").status_code == 401


def test_register_duplicate_via_api_returns_409(db_engine: Engine) -> None:
    client = build_client(db_engine)
    client.post("/auth/register", json={"email": "dup@example.com", "password": "secret123"})

    second = client.post("/auth/register", json={"email": "dup@example.com", "password": "secret123"})

    assert second.status_code == 409


def test_login_invalid_via_api_returns_401(db_engine: Engine) -> None:
    client = build_client(db_engine)
    client.post("/auth/register", json={"email": "carol@example.com", "password": "secret123"})

    response = client.post("/auth/login", json={"email": "carol@example.com", "password": "nope"})

    assert response.status_code == 401


def test_register_short_password_returns_422(db_engine: Engine) -> None:
    client = build_client(db_engine)

    response = client.post("/auth/register", json={"email": "short@example.com", "password": "123"})

    assert response.status_code == 422


def test_register_with_admin_email_sets_is_admin(db_engine: Engine, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(SETTINGS, "ADMIN_EMAILS", "admin@example.com, other@example.com")
    service = build_service(db_engine)

    user, _ = service.register("Admin@Example.com", "secret123", None)

    assert user.is_admin is True


def test_register_with_non_admin_email_keeps_is_admin_false(db_engine: Engine, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(SETTINGS, "ADMIN_EMAILS", "admin@example.com")
    service = build_service(db_engine)

    user, _ = service.register("user@example.com", "secret123", None)

    assert user.is_admin is False


def test_login_restores_admin_flag(db_engine: Engine, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(SETTINGS, "ADMIN_EMAILS", "admin@example.com")
    service = build_service(db_engine)
    service.register("admin@example.com", "secret123", None)

    users = UserRepository(db_engine)
    registered = users.get_by_email("admin@example.com")
    assert registered is not None
    users.set_is_admin(registered.id, is_admin=False)

    user, _ = service.login("admin@example.com", "secret123", None)

    assert user.is_admin is True


def test_me_returns_is_admin(db_engine: Engine, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(SETTINGS, "ADMIN_EMAILS", "admin@example.com")
    client = build_client(db_engine)

    registered = client.post("/auth/register", json={"email": "admin@example.com", "password": "secret123"})
    assert registered.status_code == 201
    assert registered.json()["is_admin"] is True

    me = client.get("/auth/me")
    assert me.status_code == 200
    assert me.json()["is_admin"] is True
