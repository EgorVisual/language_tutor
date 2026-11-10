from fastapi import Depends
from core.database import get_async_db
from sqlalchemy.ext.asyncio import AsyncSession
from ai_language_tutor.services.stories.presets.service import StoryPresetService
from ai_language_tutor.domain.repositories.story_preset_repository import StoryPresetRepository


async def get_story_preset_service(db: AsyncSession = Depends(get_async_db)) -> StoryPresetService:  # noqa: B008
    return StoryPresetService(repository=StoryPresetRepository(db))
