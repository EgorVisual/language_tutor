from datetime import datetime, timezone
from unittest.mock import Mock, AsyncMock

import pytest
from ai_language_tutor.services.stories.presets.service import (
    StoryPresetService,
    StoryPresetLanguageError,
    StoryPresetNotFoundError,
    StoryPresetValidationError,
    SystemPresetModificationError,
)


def make_preset(**overrides: object) -> Mock:
    values: dict[str, object] = {
        "id": 1,
        "name": "Past tenses",
        "prompt": "Use past tenses.",
        "language": "en",
        "is_system": False,
        "user_id": "u1",
        "created_at": datetime(2025, 1, 1, tzinfo=timezone.utc),
    }
    values.update(overrides)
    preset = Mock()
    for key, value in values.items():
        setattr(preset, key, value)
    return preset


async def test_create_rejects_empty_name() -> None:
    service = StoryPresetService(repository=AsyncMock())

    with pytest.raises(StoryPresetValidationError):
        await service.create_preset("u1", "  ", "Use past tenses.", "en")


async def test_create_rejects_empty_prompt() -> None:
    service = StoryPresetService(repository=AsyncMock())

    with pytest.raises(StoryPresetValidationError):
        await service.create_preset("u1", "Past tenses", "   ", "en")


async def test_create_rejects_unknown_language() -> None:
    service = StoryPresetService(repository=AsyncMock())

    with pytest.raises(StoryPresetLanguageError):
        await service.create_preset("u1", "Past tenses", "Use past tenses.", "xx")


async def test_create_strips_and_delegates() -> None:
    repository = AsyncMock()
    repository.create.return_value = make_preset()
    service = StoryPresetService(repository=repository)

    await service.create_preset("u1", "  Past tenses  ", "  Use past tenses.  ", "en")

    repository.create.assert_awaited_once_with("u1", "Past tenses", "Use past tenses.", "en")


async def test_update_forbidden_for_system_preset() -> None:
    repository = AsyncMock()
    repository.get_by_id.return_value = make_preset(is_system=True, user_id=None)
    service = StoryPresetService(repository=repository)

    with pytest.raises(SystemPresetModificationError):
        await service.update_preset(1, "u1", "New name", "New prompt")


async def test_delete_forbidden_for_system_preset() -> None:
    repository = AsyncMock()
    repository.get_by_id.return_value = make_preset(is_system=True, user_id=None)
    service = StoryPresetService(repository=repository)

    with pytest.raises(SystemPresetModificationError):
        await service.delete_preset(1, "u1")


async def test_update_foreign_preset_returns_not_found() -> None:
    repository = AsyncMock()
    repository.get_by_id.return_value = make_preset(user_id="other-user")
    service = StoryPresetService(repository=repository)

    with pytest.raises(StoryPresetNotFoundError):
        await service.update_preset(1, "u1", "New name", "New prompt")


async def test_delete_foreign_preset_returns_not_found() -> None:
    repository = AsyncMock()
    repository.get_by_id.return_value = make_preset(user_id="other-user")
    service = StoryPresetService(repository=repository)

    with pytest.raises(StoryPresetNotFoundError):
        await service.delete_preset(1, "u1")


async def test_update_missing_preset_returns_not_found() -> None:
    repository = AsyncMock()
    repository.get_by_id.return_value = None
    service = StoryPresetService(repository=repository)

    with pytest.raises(StoryPresetNotFoundError):
        await service.update_preset(999, "u1", "New name", "New prompt")


async def test_list_presets_returns_serialized_dicts() -> None:
    repository = AsyncMock()
    repository.fetch_for_language.return_value = [make_preset()]
    service = StoryPresetService(repository=repository)

    result = await service.list_presets("en", "u1")

    repository.fetch_for_language.assert_awaited_once_with("en", "u1")
    assert result[0]["id"] == 1
    assert result[0]["is_system"] is False
    assert result[0]["user_id"] == "u1"
