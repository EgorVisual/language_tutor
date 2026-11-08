from collections.abc import Callable

from fastapi import FastAPI
from sqlalchemy.orm import Session
from sqlalchemy.engine import Engine
from fastapi.testclient import TestClient
from ai_language_tutor.domain.user import User
from core.dependecies.gamification import get_gamification_service
from ai_language_tutor.services.gamification.service import GamificationService

from api.v1.routes.gamification import router as gamification_router


def _create_user(db_engine: Engine, user_id: str = "user-1") -> None:
    with Session(db_engine) as session:
        session.add(User(id=user_id, email=f"{user_id}@example.com", password_hash="x"))  # noqa: S106
        session.commit()


def _build_client(db_engine: Engine, factory: Callable[[FastAPI], TestClient]) -> TestClient:
    service = GamificationService(db_engine)
    app = FastAPI()
    app.include_router(gamification_router, prefix="/api/v1")
    app.dependency_overrides[get_gamification_service] = lambda: service
    return factory(app)


def test_get_gamification_returns_defaults(
    db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]
) -> None:
    _create_user(db_engine)
    client = _build_client(db_engine, auth_client_factory)

    response = client.get("/api/v1/gamification/")

    assert response.status_code == 200
    body = response.json()
    assert body["total_xp"] == 0
    assert body["level"] == 1
    assert body["current_streak"] == 0
    assert body["freezes_available"] == 1
    assert body["daily_goal"]["goal"] == 20
    assert body["daily_goal"]["xp_today"] == 0
    assert body["daily_goal"]["reached"] is False


def test_put_daily_goal_persists(db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]) -> None:
    _create_user(db_engine)
    client = _build_client(db_engine, auth_client_factory)

    response = client.put("/api/v1/gamification/daily-goal", json={"daily_goal": 20})

    assert response.status_code == 200
    assert response.json()["daily_goal"]["goal"] == 20

    follow_up = client.get("/api/v1/gamification/")
    assert follow_up.json()["daily_goal"]["goal"] == 20


def test_put_daily_goal_can_remove(db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]) -> None:
    _create_user(db_engine)
    client = _build_client(db_engine, auth_client_factory)
    client.put("/api/v1/gamification/daily-goal", json={"daily_goal": 20})

    response = client.put("/api/v1/gamification/daily-goal", json={"daily_goal": None})

    assert response.status_code == 200
    assert response.json()["daily_goal"]["goal"] is None


def test_put_daily_goal_rejects_out_of_range(
    db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]
) -> None:
    _create_user(db_engine)
    client = _build_client(db_engine, auth_client_factory)

    assert client.put("/api/v1/gamification/daily-goal", json={"daily_goal": 0}).status_code == 422
    assert client.put("/api/v1/gamification/daily-goal", json={"daily_goal": 501}).status_code == 422
