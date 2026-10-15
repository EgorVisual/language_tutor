from core.dependecies.translation import get_word_translator
from ai_language_tutor.services.cards.service import CardService
from ai_language_tutor.services.decks.daily_goal.service import DailyGoalService
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository


def get_card_service() -> CardService:
    card_repository = CardRepository()
    deck_repository = DeckRepository()
    return CardService(
        card_repository,
        deck_repository=deck_repository,
        translator=get_word_translator(),
        daily_goal_service=DailyGoalService(
            deck_repository=deck_repository,
            card_repository=card_repository,
        ),
    )
