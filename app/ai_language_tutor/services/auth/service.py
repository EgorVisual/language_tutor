from datetime import datetime, timezone, timedelta

from core.config import SETTINGS
from core.security import hash_password, verify_password, hash_session_token, generate_session_token
from ai_language_tutor.domain.models.user import User
from ai_language_tutor.domain.repositories.user_repository import UserRepository
from ai_language_tutor.domain.repositories.session_repository import SessionRepository


class InvalidCredentialsError(Exception):
    pass


class EmailAlreadyRegisteredError(Exception):
    pass


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AuthService:
    def __init__(self, user_repository: UserRepository, session_repository: SessionRepository) -> None:
        self._users = user_repository
        self._sessions = session_repository

    def _user_to_dict(self, user: User) -> dict[str, object]:
        return {
            "id": user.id,
            "email": user.email,
            "created_at": user.created_at.isoformat(),
        }

    def register(self, email: str, password: str, user_agent: str | None) -> tuple[User, str]:
        user = self._users.create(email.lower().strip(), hash_password(password))
        if user is None:
            raise EmailAlreadyRegisteredError
        token = self._create_session(user, user_agent)
        return user, token

    def login(self, email: str, password: str, user_agent: str | None) -> tuple[User, str]:
        user = self._users.get_by_email(email.lower().strip())
        if user is None or not verify_password(password, user.password_hash):
            raise InvalidCredentialsError
        token = self._create_session(user, user_agent)
        return user, token

    def logout(self, token: str) -> None:
        if not token:
            return
        self._sessions.delete_by_token(hash_session_token(token))

    def _create_session(self, user: User, user_agent: str | None) -> str:
        token = generate_session_token()
        expires_at = _utcnow() + timedelta(days=SETTINGS.SESSION_TTL_DAYS)
        self._sessions.create(hash_session_token(token), user.id, expires_at, user_agent)
        return token  # type: ignore[no-any-return]

    def get_current_user(self, token: str) -> User | None:
        if not token:
            return None
        session = self._sessions.get_valid_by_token(hash_session_token(token), _utcnow())
        if session is None:
            return None
        user = self._users.get_by_id(session.user_id)
        return user if user and user.is_active else None
