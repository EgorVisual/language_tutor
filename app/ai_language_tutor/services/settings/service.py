from typing import Any

from ai_language_tutor.languages.registry import list_languages, language_public_dict
from ai_language_tutor.domain.repositories.user_repository import UserRepository


class UserNotFoundError(Exception):
    pass


class UserSettingsService:
    def __init__(self, user_repository: UserRepository) -> None:
        self._user_repository = user_repository

    def _serialize(self, support_language: str) -> dict[str, Any]:
        return {
            "support_language": support_language,
            "available_languages": [language_public_dict(pack) for pack in list_languages()],
        }

    async def get_settings(self, user_id: str) -> dict[str, Any]:
        user = await self._user_repository.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError(user_id)
        return self._serialize(user.support_language)

    async def update_support_language(self, user_id: str, language: str) -> dict[str, Any]:
        user = await self._user_repository.update_support_language(user_id, language)
        if user is None:
            raise UserNotFoundError(user_id)
        return self._serialize(user.support_language)
