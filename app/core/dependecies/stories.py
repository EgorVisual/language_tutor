from fastapi import Depends
from core.database import get_async_db
from core.dependecies.cards import get_card_service
from sqlalchemy.ext.asyncio import AsyncSession
from core.dependecies.translation import get_word_translator
from ai_language_tutor.services.stories.service import StoryService
from ai_language_tutor.services.activity.service import ActivityLogService
from ai_language_tutor.services.gamification.service import GamificationService
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository
from ai_language_tutor.domain.repositories.story_repository import StoryRepository
from ai_language_tutor.services.stories.validation.validator import StoryValidator
from ai_language_tutor.domain.repositories.story_preset_repository import StoryPresetRepository
from ai_language_tutor.services.stories.generation.openrouter_generator import OpenRouterStoryGenerator
from ai_language_tutor.domain.repositories.story_generation_settings_repository import StoryGenerationSettingsRepository
from ai_language_tutor.domain.repositories.story_quiz_question_count_repository import StoryQuizQuestionCountRepository


async def get_story_service(db: AsyncSession = Depends(get_async_db)) -> StoryService:  # noqa: B008
    return StoryService(
        story_repository=StoryRepository(db),
        card_repository=CardRepository(db),
        deck_repository=DeckRepository(db),
        preset_repository=StoryPresetRepository(db),
        generator=OpenRouterStoryGenerator(),
        card_service=await get_card_service(db),
        translator=get_word_translator(),
        gamification_service=GamificationService(db),
        activity_log_service=ActivityLogService(db),
        quiz_question_count_repository=StoryQuizQuestionCountRepository(db),
        generation_settings_repository=StoryGenerationSettingsRepository(db),
        validator=StoryValidator(),
    )
