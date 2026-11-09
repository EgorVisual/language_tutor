from core.dependecies.cards import get_card_service
from core.dependecies.translation import get_word_translator
from ai_language_tutor.services.stories.service import StoryService
from ai_language_tutor.services.activity.service import ActivityLogService
from ai_language_tutor.services.gamification.service import GamificationService
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository
from ai_language_tutor.domain.repositories.story_repository import StoryRepository
from ai_language_tutor.domain.repositories.story_preset_repository import StoryPresetRepository
from ai_language_tutor.services.stories.generation.openrouter_generator import OpenRouterStoryGenerator


def get_story_service() -> StoryService:
    return StoryService(
        story_repository=StoryRepository(),
        card_repository=CardRepository(),
        deck_repository=DeckRepository(),
        preset_repository=StoryPresetRepository(),
        generator=OpenRouterStoryGenerator(),
        card_service=get_card_service(),
        translator=get_word_translator(),
        gamification_service=GamificationService(),
        activity_log_service=ActivityLogService(),
    )
