from ai_language_tutor.cards import CardService, CardRepository


def get_card_service() -> CardService:
    return CardService(CardRepository())
