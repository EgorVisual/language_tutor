from typing import Annotated

from fastapi import Depends, Request, Response, APIRouter, HTTPException, status
from core.config import SETTINGS
from core.security import set_session_cookie, clear_session_cookie
from core.dependecies.auth import get_auth_service, get_current_user
from ai_language_tutor.domain.user import User
from ai_language_tutor.services.auth.service import (
    AuthService,
    InvalidCredentialsError,
    EmailAlreadyRegisteredError,
)

from api.v1.scheme.auth import UserResponse, AuthLoginRequest, AuthRegisterRequest


router = APIRouter()


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=UserResponse)
async def register(
    request: Request,
    payload: AuthRegisterRequest,
    response: Response,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> UserResponse:
    try:
        user, token = await auth_service.register(payload.email, payload.password, request.headers.get("user-agent"))
    except EmailAlreadyRegisteredError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    set_session_cookie(response, token)
    return UserResponse(id=user.id, email=user.email, created_at=user.created_at.isoformat(), is_admin=user.is_admin)


@router.post("/login", response_model=UserResponse)
async def login(
    request: Request,
    payload: AuthLoginRequest,
    response: Response,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> UserResponse:
    try:
        user, token = await auth_service.login(payload.email, payload.password, request.headers.get("user-agent"))
    except InvalidCredentialsError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    set_session_cookie(response, token)
    return UserResponse(id=user.id, email=user.email, created_at=user.created_at.isoformat(), is_admin=user.is_admin)


@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> dict[str, str]:
    token = request.cookies.get(SETTINGS.SESSION_COOKIE_NAME)
    await auth_service.logout(token or "")
    clear_session_cookie(response)
    return {"status": "ok"}


@router.get("/me", response_model=UserResponse)
def me(current_user: Annotated[User, Depends(get_current_user)]) -> UserResponse:
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        created_at=current_user.created_at.isoformat(),
        is_admin=current_user.is_admin,
    )
