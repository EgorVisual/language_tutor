from ai_language_tutor.services.stories.presets.service import StoryPresetService
from ai_language_tutor.domain.repositories.story_preset_repository import StoryPresetRepository


def get_story_preset_service() -> StoryPresetService:
    return StoryPresetService(repository=StoryPresetRepository())
