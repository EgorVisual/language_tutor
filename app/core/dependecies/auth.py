
from fastapi import Depends, Request, HTTPException, status
from core.config import SETTINGS
from ai_language_tutor.domain.models.user import User
from ai_language_tutor.services.auth.service import AuthService
from ai_language_tutor.domain.repositories.user_repository import UserRepository
from ai_language_tutor.domain.repositories.session_repository import SessionRepository


def get_auth_service() -> AuthService:
    return AuthService(UserRepository(), SessionRepository())


def get_current_user(request: Request, auth_service: AuthService = Depends(get_auth_service)) -> User:  # noqa: B008
    token = request.cookies.get(SETTINGS.SESSION_COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    user = auth_service.get_current_user(token)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return user
