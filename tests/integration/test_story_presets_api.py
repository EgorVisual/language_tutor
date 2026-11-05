from types import SimpleNamespace

from fastapi import FastAPI
from sqlalchemy.orm import Session
from sqlalchemy.engine import Engine
from fastapi.testclient import TestClient
from core.dependecies.auth import get_current_user
from core.dependecies.story_presets import get_story_preset_service
from ai_language_tutor.domain.models.story_preset import StoryPreset
from ai_language_tutor.services.stories.presets.service import StoryPresetService
from ai_language_tutor.domain.repositories.story_preset_repository import StoryPresetRepository

from api.v1.routes.story_presets import router


def build_client(db_engine: Engine, user_id: str = "user-1") -> TestClient:
    repository = StoryPresetRepository(db_engine)
    service = StoryPresetService(repository=repository)
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")
    app.dependency_overrides[get_story_preset_service] = lambda: service
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=user_id, support_language="ru")
    return TestClient(app)


def _insert_preset(
    db_engine: Engine,
    name: str,
    prompt: str,
    language: str = "en",
    is_system: bool = False,
    user_id: str | None = "user-1",
) -> int:
    with Session(db_engine) as session:
        preset = StoryPreset(
            name=name,
            prompt=prompt,
            language=language,
            is_system=is_system,
            user_id=user_id,
        )
        session.add(preset)
        session.commit()
        session.refresh(preset)
        return int(preset.id)


def test_create_and_list_preset(db_engine: Engine) -> None:
    system_id = _insert_preset(db_engine, "Past tenses", "Use past tenses.", is_system=True, user_id=None)
    foreign_id = _insert_preset(db_engine, "Foreign", "Foreign prompt.", user_id="other-user")
    client = build_client(db_engine)

    created = client.post(
        "/api/v1/story-presets/",
        json={"name": "My preset", "prompt": "Focus on conditionals.", "language": "en"},
    )
    assert created.status_code == 201
    body = created.json()
    assert body["is_system"] is False
    assert body["user_id"] == "user-1"
    assert body["name"] == "My preset"

    listed = client.get("/api/v1/story-presets/", params={"language": "en"})
    assert listed.status_code == 200
    ids = {item["id"] for item in listed.json()}
    assert system_id in ids
    assert body["id"] in ids
    assert foreign_id not in ids


def test_update_own_preset(db_engine: Engine) -> None:
    preset_id = _insert_preset(db_engine, "Old name", "Old prompt.")
    client = build_client(db_engine)

    response = client.patch(
        f"/api/v1/story-presets/{preset_id}",
        json={"name": "New name", "prompt": "New prompt."},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "New name"
    assert body["prompt"] == "New prompt."


def test_delete_own_preset(db_engine: Engine) -> None:
    preset_id = _insert_preset(db_engine, "To delete", "Prompt.")
    client = build_client(db_engine)

    assert client.delete(f"/api/v1/story-presets/{preset_id}").status_code == 200
    listed = client.get("/api/v1/story-presets/", params={"language": "en"}).json()
    assert preset_id not in {item["id"] for item in listed}


def test_system_preset_cannot_be_modified(db_engine: Engine) -> None:
    preset_id = _insert_preset(db_engine, "System preset", "Prompt.", is_system=True, user_id=None)
    client = build_client(db_engine)

    patch = client.patch(
        f"/api/v1/story-presets/{preset_id}",
        json={"name": "Hacked", "prompt": "Hacked."},
    )
    assert patch.status_code == 403

    delete = client.delete(f"/api/v1/story-presets/{preset_id}")
    assert delete.status_code == 403


def test_foreign_preset_returns_404(db_engine: Engine) -> None:
    preset_id = _insert_preset(db_engine, "Other user preset", "Prompt.", user_id="other-user")
    client = build_client(db_engine, user_id="user-1")

    patch = client.patch(
        f"/api/v1/story-presets/{preset_id}",
        json={"name": "Hacked", "prompt": "Hacked."},
    )
    assert patch.status_code == 404

    delete = client.delete(f"/api/v1/story-presets/{preset_id}")
    assert delete.status_code == 404


def test_create_with_unknown_language_returns_422(db_engine: Engine) -> None:
    client = build_client(db_engine)

    response = client.post(
        "/api/v1/story-presets/",
        json={"name": "Preset", "prompt": "Prompt.", "language": "xx"},
    )
    assert response.status_code == 422


def test_create_with_empty_name_returns_422(db_engine: Engine) -> None:
    client = build_client(db_engine)

    response = client.post(
        "/api/v1/story-presets/",
        json={"name": "", "prompt": "Prompt.", "language": "en"},
    )
    assert response.status_code == 422


def test_create_with_empty_prompt_returns_422(db_engine: Engine) -> None:
    client = build_client(db_engine)

    response = client.post(
        "/api/v1/story-presets/",
        json={"name": "Preset", "prompt": "", "language": "en"},
    )
    assert response.status_code == 422
