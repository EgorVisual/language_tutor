from fastapi import Depends
from core.database import get_async_db
from sqlalchemy.ext.asyncio import AsyncSession
from ai_language_tutor.services.settings.service import UserSettingsService
from ai_language_tutor.domain.repositories.user_repository import UserRepository


async def get_user_settings_service(db: AsyncSession = Depends(get_async_db)) -> UserSettingsService:  # noqa: B008
    return UserSettingsService(UserRepository(db))
