from ai_language_tutor.conversations import ConversationService, ConversationRepository


def get_conversation_service() -> ConversationService:
    return ConversationService(ConversationRepository())
