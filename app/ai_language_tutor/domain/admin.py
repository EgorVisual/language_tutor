from fastapi import FastAPI
from sqladmin import Admin
from core.config import SETTINGS
from core.database import SessionLocal, async_session_maker
from sqlalchemy.orm import sessionmaker
from starlette.requests import Request
from starlette.responses import Response, RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqladmin.authentication import AuthenticationBackend
from ai_language_tutor.domain.card.admin import CardAdmin
from ai_language_tutor.domain.deck.admin import DeckAdmin
from ai_language_tutor.domain.user.admin import UserAdmin
from ai_language_tutor.domain.user.model import User
from ai_language_tutor.domain.story.admin import StoryAdmin, StoryQuizQuestionCountAdmin, StoryGenerationSettingsAdmin
from ai_language_tutor.domain.session.admin import SessionAdmin
from ai_language_tutor.services.auth.service import AuthService
from ai_language_tutor.domain.ai_economy.admin import AiSettingAdmin
from ai_language_tutor.domain.conversation.admin import MessageAdmin, ConversationAdmin
from ai_language_tutor.domain.gamification.admin import XpCoefficientAdmin
from ai_language_tutor.domain.story_preset.admin import StoryPresetAdmin
from ai_language_tutor.domain.repositories.user_repository import UserRepository
from ai_language_tutor.domain.repositories.session_repository import SessionRepository


class AdminAuth(AuthenticationBackend):
    def __init__(self, async_session_factory: async_sessionmaker[AsyncSession] | None = None) -> None:
        self.middlewares: list = []
        self._async_session_factory = async_session_factory or async_session_maker

    async def _get_user(self, request: Request) -> User | None:
        token = request.cookies.get(SETTINGS.SESSION_COOKIE_NAME)
        if not token:
            return None
        async with self._async_session_factory() as session:
            auth_service = AuthService(UserRepository(session), SessionRepository(session))
            return await auth_service.get_current_user(token)

    async def login(self, request: Request) -> bool:
        return False

    async def logout(self, request: Request) -> Response | bool:
        return False

    async def authenticate(self, request: Request) -> Response | bool:
        user = await self._get_user(request)
        if user is None:
            return RedirectResponse("/")
        if not user.is_admin:
            return Response(status_code=403)
        return True


def setup_admin(
    app: FastAPI,
    session_maker: sessionmaker | None = None,
    async_session_factory: async_sessionmaker[AsyncSession] | None = None,
) -> Admin:
    admin = Admin(
        app,
        session_maker=session_maker or SessionLocal,
        authentication_backend=AdminAuth(async_session_factory),
        base_url="/admin",
    )
    admin.add_view(UserAdmin)
    admin.add_view(SessionAdmin)
    admin.add_view(DeckAdmin)
    admin.add_view(CardAdmin)
    admin.add_view(ConversationAdmin)
    admin.add_view(MessageAdmin)
    admin.add_view(StoryAdmin)
    admin.add_view(StoryPresetAdmin)
    admin.add_view(XpCoefficientAdmin)
    admin.add_view(StoryQuizQuestionCountAdmin)
    admin.add_view(StoryGenerationSettingsAdmin)
    admin.add_view(AiSettingAdmin)
    return admin
