from core.dependecies.translation import get_word_translator
from ai_language_tutor.services.cards.service import CardService
from ai_language_tutor.services.activity.service import ActivityLogService
from ai_language_tutor.services.gamification.service import GamificationService
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository


def get_card_service() -> CardService:
    card_repository = CardRepository()
    deck_repository = DeckRepository()
    return CardService(
        card_repository,
        deck_repository=deck_repository,
        translator=get_word_translator(),
        gamification_service=GamificationService(),
        activity_log_service=ActivityLogService(),
    )
