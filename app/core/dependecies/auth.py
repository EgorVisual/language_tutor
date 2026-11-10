from fastapi import Depends, Request, HTTPException, status
from core.config import SETTINGS
from core.database import get_async_db
from sqlalchemy.ext.asyncio import AsyncSession
from ai_language_tutor.domain.user import User
from ai_language_tutor.services.auth.service import AuthService
from ai_language_tutor.domain.repositories.user_repository import UserRepository
from ai_language_tutor.domain.repositories.session_repository import SessionRepository


async def get_auth_service(db: AsyncSession = Depends(get_async_db)) -> AuthService:  # noqa: B008
    return AuthService(UserRepository(db), SessionRepository(db))


async def get_current_user(
    request: Request,
    auth_service: AuthService = Depends(get_auth_service),  # noqa: B008
) -> User:
    token = request.cookies.get(SETTINGS.SESSION_COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    user = await auth_service.get_current_user(token)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return user
