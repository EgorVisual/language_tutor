from ai_language_tutor.services.decks.service import DeckService
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository
from ai_language_tutor.services.decks.difficulty_scoring.service import DifficultyScoringService
from ai_language_tutor.services.decks.difficulty_scoring.openrouter_scorer import OpenRouterDifficultyScorer


def get_deck_service() -> DeckService:
    return DeckService(DeckRepository())


def get_difficulty_scoring_service() -> DifficultyScoringService:
    return DifficultyScoringService(
        card_repository=CardRepository(),
        deck_repository=DeckRepository(),
        scorer=OpenRouterDifficultyScorer(),
    )