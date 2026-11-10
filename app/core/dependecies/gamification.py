from fastapi import Depends
from core.database import get_async_db
from sqlalchemy.ext.asyncio import AsyncSession
from ai_language_tutor.services.gamification.service import GamificationService


async def get_gamification_service(db: AsyncSession = Depends(get_async_db)) -> GamificationService:  # noqa: B008
    return GamificationService(db)
