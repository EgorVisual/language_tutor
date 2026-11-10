from http import HTTPStatus

from fastapi import Depends, APIRouter, HTTPException
from core.dependecies.auth import get_current_user
from core.dependecies.settings import get_user_settings_service
from ai_language_tutor.domain.user import User
from ai_language_tutor.services.settings.service import UserNotFoundError, UserSettingsService

from api.v1.scheme.settings import SettingsResponse, UpdateSettingsRequest


router = APIRouter(prefix="/settings")


@router.get("/", status_code=HTTPStatus.OK)
async def get_settings(
    current_user: User = Depends(get_current_user),  # noqa: B008
    settings_service: UserSettingsService = Depends(get_user_settings_service),  # noqa: B008
) -> SettingsResponse:
    try:
        return SettingsResponse(**await settings_service.get_settings(current_user.id))
    except UserNotFoundError:
        raise HTTPException(status_code=404, detail="User not found")


@router.patch("/", status_code=HTTPStatus.OK)
async def update_settings(
    body: UpdateSettingsRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    settings_service: UserSettingsService = Depends(get_user_settings_service),  # noqa: B008
) -> SettingsResponse:
    try:
        return SettingsResponse(
            **await settings_service.update_support_language(current_user.id, body.support_language)
        )
    except UserNotFoundError:
        raise HTTPException(status_code=404, detail="User not found")
