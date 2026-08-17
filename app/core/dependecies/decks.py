from ai_language_tutor.decks import DeckService, DeckRepository


def get_deck_service() -> DeckService:
    return DeckService(DeckRepository())