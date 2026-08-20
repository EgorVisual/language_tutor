from ai_language_tutor.services.decks.service import DeckService
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository


def get_deck_service() -> DeckService:
    return DeckService(DeckRepository())
