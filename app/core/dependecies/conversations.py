from fastapi import Depends
from core.database import get_async_db
from sqlalchemy.ext.asyncio import AsyncSession
from ai_language_tutor.services.gamification.service import GamificationService
from ai_language_tutor.services.conversations.service import ConversationService
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository
from ai_language_tutor.domain.repositories.conversation_repository import ConversationRepository


async def get_conversation_service(db: AsyncSession = Depends(get_async_db)) -> ConversationService:  # noqa: B008
    return ConversationService(
        ConversationRepository(db),
        DeckRepository(db),
        gamification_service=GamificationService(db),
    )
