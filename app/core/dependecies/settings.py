from ai_language_tutor.services.settings.service import UserSettingsService
from ai_language_tutor.domain.repositories.user_repository import UserRepository


def get_user_settings_service() -> UserSettingsService:
    return UserSettingsService(UserRepository())
