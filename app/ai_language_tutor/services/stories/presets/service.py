from typing import Any

from ai_language_tutor.languages.registry import is_registered
from ai_language_tutor.domain.story_preset import StoryPreset
from ai_language_tutor.domain.repositories.story_preset_repository import StoryPresetRepository


class StoryPresetNotFoundError(Exception):
    pass


class SystemPresetModificationError(Exception):
    pass


class StoryPresetValidationError(Exception):
    pass


class StoryPresetLanguageError(Exception):
    pass


def preset_to_dict(preset: StoryPreset) -> dict[str, Any]:
    return {
        "id": preset.id,
        "name": preset.name,
        "prompt": preset.prompt,
        "language": preset.language,
        "is_system": preset.is_system,
        "user_id": preset.user_id,
        "created_at": preset.created_at.isoformat(),
    }


class StoryPresetService:
    def __init__(self, repository: StoryPresetRepository) -> None:
        self._repository = repository

    async def list_presets(self, language: str, user_id: str) -> list[dict[str, Any]]:
        return [preset_to_dict(preset) for preset in await self._repository.fetch_for_language(language, user_id)]

    async def create_preset(self, user_id: str, name: str, prompt: str, language: str) -> dict[str, Any]:
        clean_name, clean_prompt = self._validate_name_prompt(name, prompt)
        if not is_registered(language):
            raise StoryPresetLanguageError(language)
        preset = await self._repository.create(user_id, clean_name, clean_prompt, language)
        return preset_to_dict(preset)

    async def update_preset(self, preset_id: int, user_id: str, name: str, prompt: str) -> dict[str, Any]:
        clean_name, clean_prompt = self._validate_name_prompt(name, prompt)
        await self._get_owned(preset_id, user_id)
        updated = await self._repository.update(preset_id, clean_name, clean_prompt)
        if updated is None:
            raise StoryPresetNotFoundError(preset_id)
        return preset_to_dict(updated)

    async def delete_preset(self, preset_id: int, user_id: str) -> bool:
        await self._get_owned(preset_id, user_id)
        return await self._repository.delete(preset_id)  # type: ignore[no-any-return]

    async def _get_owned(self, preset_id: int, user_id: str) -> StoryPreset:
        preset = await self._repository.get_by_id(preset_id)
        if preset is None:
            raise StoryPresetNotFoundError(preset_id)
        if preset.is_system:
            raise SystemPresetModificationError(preset_id)
        if preset.user_id != user_id:
            raise StoryPresetNotFoundError(preset_id)
        return preset

    @staticmethod
    def _validate_name_prompt(name: str, prompt: str) -> tuple[str, str]:
        clean_name = name.strip()
        clean_prompt = prompt.strip()
        if not clean_name:
            raise StoryPresetValidationError("name")
        if not clean_prompt:
            raise StoryPresetValidationError("prompt")
        return clean_name, clean_prompt
