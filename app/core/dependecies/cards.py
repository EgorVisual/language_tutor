from core.dependecies.translation import get_word_translator
from ai_language_tutor.services.cards.service import CardService
from ai_language_tutor.domain.repositories.card_repository import CardRepository


def get_card_service() -> CardService:
    return CardService(CardRepository(), translator=get_word_translator())
