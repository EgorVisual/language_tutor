from fastapi import Depends
from core.database import get_async_db
from sqlalchemy.ext.asyncio import AsyncSession
from ai_language_tutor.services.activity.service import ActivityLogService


async def get_activity_log_service(db: AsyncSession = Depends(get_async_db)) -> ActivityLogService:  # noqa: B008
    return ActivityLogService(db)
