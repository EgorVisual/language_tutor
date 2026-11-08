from core.dependecies.translation import get_word_translator
from ai_language_tutor.services.decks.service import DeckService
from ai_language_tutor.services.decks.processing.service import DeckProcessingService
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository
from ai_language_tutor.services.decks.difficulty_scoring.openrouter_scorer import OpenRouterDifficultyScorer


def get_deck_service() -> DeckService:
    return DeckService(DeckRepository())


def get_deck_processing_service() -> DeckProcessingService:
    return DeckProcessingService(
        card_repository=CardRepository(),
        deck_repository=DeckRepository(),
        scorer=OpenRouterDifficultyScorer(),
        translator=get_word_translator(),
    )
