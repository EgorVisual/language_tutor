from collections.abc import Callable

from fastapi import FastAPI
from sqlalchemy.orm import Session
from sqlalchemy.engine import Engine
from fastapi.testclient import TestClient
from core.dependecies.activity import get_activity_log_service
from ai_language_tutor.domain.user import User
from ai_language_tutor.services.activity.service import ActivityLogService

from api.v1.routes.activity import router as activity_router


def _create_user(db_engine: Engine, user_id: str) -> None:
    with Session(db_engine) as session:
        session.add(User(id=user_id, email=f"{user_id}@example.com", password_hash="x"))  # noqa: S106
        session.commit()


def _build_client(db_engine: Engine, factory: Callable[[FastAPI], TestClient]) -> TestClient:
    service = ActivityLogService(db_engine)
    app = FastAPI()
    app.include_router(activity_router, prefix="/api/v1")
    app.dependency_overrides[get_activity_log_service] = lambda: service
    return factory(app)


def test_activity_returns_only_current_user_events(
    db_engine: Engine, auth_client_factory: Callable[[FastAPI], TestClient]
) -> None:
    _create_user(db_engine, "user-1")
    _create_user(db_engine, "user-2")
    service = ActivityLogService(db_engine)
    service.record_card_review("user-1", 1, "good")
    service.record_card_review("user-2", 2, "easy")
    client = _build_client(db_engine, auth_client_factory)

    response = client.get("/api/v1/activity/")

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["entity_id"] == "1"
    assert body[0]["payload"] == {"grade": "good"}


def test_activity_requires_session(db_engine: Engine) -> None:
    app = FastAPI()
    app.include_router(activity_router, prefix="/api/v1")
    app.dependency_overrides[get_activity_log_service] = lambda: ActivityLogService(db_engine)
    client = TestClient(app)

    response = client.get("/api/v1/activity/")

    assert response.status_code == 401
