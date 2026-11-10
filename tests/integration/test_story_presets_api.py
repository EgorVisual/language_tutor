from types import SimpleNamespace

from httpx import AsyncClient, ASGITransport
from fastapi import FastAPI
from core.dependecies.auth import get_current_user
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from core.dependecies.story_presets import get_story_preset_service
from ai_language_tutor.domain.story_preset import StoryPreset
from ai_language_tutor.services.stories.presets.service import StoryPresetService
from ai_language_tutor.domain.repositories.story_preset_repository import StoryPresetRepository

from api.v1.routes.story_presets import router


def build_client(session: AsyncSession, user_id: str = "user-1") -> AsyncClient:
    repository = StoryPresetRepository(session)
    service = StoryPresetService(repository=repository)
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")
    app.dependency_overrides[get_story_preset_service] = lambda: service
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=user_id, support_language="ru")
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")  # type: ignore[arg-type]


async def _insert_preset(
    session: AsyncSession,
    name: str,
    prompt: str,
    language: str = "en",
    is_system: bool = False,
    user_id: str | None = "user-1",
) -> int:
    preset = StoryPreset(
        name=name,
        prompt=prompt,
        language=language,
        is_system=is_system,
        user_id=user_id,
    )
    session.add(preset)
    await session.commit()
    await session.refresh(preset)
    return int(preset.id)


async def test_create_and_list_preset(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        system_id = await _insert_preset(session, "Past tenses", "Use past tenses.", is_system=True, user_id=None)
        foreign_id = await _insert_preset(session, "Foreign", "Foreign prompt.", user_id="other-user")
        client = build_client(session)

        created = await client.post(
            "/api/v1/story-presets/",
            json={"name": "My preset", "prompt": "Focus on conditionals.", "language": "en"},
        )
        assert created.status_code == 201
        body = created.json()
        assert body["is_system"] is False
        assert body["user_id"] == "user-1"
        assert body["name"] == "My preset"

        listed = await client.get("/api/v1/story-presets/", params={"language": "en"})
        assert listed.status_code == 200
        ids = {item["id"] for item in listed.json()}
        assert system_id in ids
        assert body["id"] in ids
        assert foreign_id not in ids


async def test_update_own_preset(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        preset_id = await _insert_preset(session, "Old name", "Old prompt.")
        client = build_client(session)

        response = await client.patch(
            f"/api/v1/story-presets/{preset_id}",
            json={"name": "New name", "prompt": "New prompt."},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["name"] == "New name"
        assert body["prompt"] == "New prompt."


async def test_delete_own_preset(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        preset_id = await _insert_preset(session, "To delete", "Prompt.")
        client = build_client(session)

        assert (await client.delete(f"/api/v1/story-presets/{preset_id}")).status_code == 200
        listed = (await client.get("/api/v1/story-presets/", params={"language": "en"})).json()
        assert preset_id not in {item["id"] for item in listed}


async def test_system_preset_cannot_be_modified(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        preset_id = await _insert_preset(session, "System preset", "Prompt.", is_system=True, user_id=None)
        client = build_client(session)

        patch = await client.patch(
            f"/api/v1/story-presets/{preset_id}",
            json={"name": "Hacked", "prompt": "Hacked."},
        )
        assert patch.status_code == 403

        delete = await client.delete(f"/api/v1/story-presets/{preset_id}")
        assert delete.status_code == 403


async def test_foreign_preset_returns_404(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        preset_id = await _insert_preset(session, "Other user preset", "Prompt.", user_id="other-user")
        client = build_client(session, user_id="user-1")

        patch = await client.patch(
            f"/api/v1/story-presets/{preset_id}",
            json={"name": "Hacked", "prompt": "Hacked."},
        )
        assert patch.status_code == 404

        delete = await client.delete(f"/api/v1/story-presets/{preset_id}")
        assert delete.status_code == 404


async def test_create_with_unknown_language_returns_422(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        client = build_client(session)

        response = await client.post(
            "/api/v1/story-presets/",
            json={"name": "Preset", "prompt": "Prompt.", "language": "xx"},
        )
        assert response.status_code == 422


async def test_create_with_empty_name_returns_422(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        client = build_client(session)

        response = await client.post(
            "/api/v1/story-presets/",
            json={"name": "", "prompt": "Prompt.", "language": "en"},
        )
        assert response.status_code == 422


async def test_create_with_empty_prompt_returns_422(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        client = build_client(session)

        response = await client.post(
            "/api/v1/story-presets/",
            json={"name": "Preset", "prompt": "", "language": "en"},
        )
        assert response.status_code == 422
