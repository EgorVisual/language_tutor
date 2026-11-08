from ai_language_tutor.services.gamification.service import GamificationService
from ai_language_tutor.services.conversations.service import ConversationService
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository
from ai_language_tutor.domain.repositories.conversation_repository import ConversationRepository


def get_conversation_service() -> ConversationService:
    return ConversationService(
        ConversationRepository(),
        DeckRepository(),
        gamification_service=GamificationService(),
    )
