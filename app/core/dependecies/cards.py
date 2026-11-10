from fastapi import Depends
from core.database import get_async_db
from sqlalchemy.ext.asyncio import AsyncSession
from core.dependecies.translation import get_word_translator
from ai_language_tutor.services.cards.service import CardService
from ai_language_tutor.services.activity.service import ActivityLogService
from ai_language_tutor.services.gamification.service import GamificationService
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository


async def get_card_service(db: AsyncSession = Depends(get_async_db)) -> CardService:  # noqa: B008
    return CardService(
        CardRepository(db),
        deck_repository=DeckRepository(db),
        translator=get_word_translator(),
        gamification_service=GamificationService(db),
        activity_log_service=ActivityLogService(db),
    )
