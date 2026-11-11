from fastapi import Depends
from core.database import get_async_db
from sqlalchemy.ext.asyncio import AsyncSession
from ai_language_tutor.services.statistics.service import StatisticsService


async def get_statistics_service(db: AsyncSession = Depends(get_async_db)) -> StatisticsService:  # noqa: B008
    return StatisticsService(db)
