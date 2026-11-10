from sqlalchemy import func, text, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..card import Card
from ..deck import DEFAULT_DECK_NAME, Deck
from ..user import User
from ..conversation import Conversation


_REGISTRATION_LOCK_KEY = 918273645


async def _claim_legacy_data(session: AsyncSession, user_id: str) -> None:
    await session.execute(update(Conversation).where(Conversation.user_id.is_(None)).values(user_id=user_id))
    await session.execute(update(Deck).where(Deck.user_id.is_(None)).values(user_id=user_id))

    default_deck = (
        (await session.execute(select(Deck).where(Deck.user_id == user_id, Deck.name == DEFAULT_DECK_NAME)))
        .scalars()
        .first()
    )
    if default_deck is None:
        default_deck = Deck(user_id=user_id, name=DEFAULT_DECK_NAME)
        session.add(default_deck)
        await session.flush()

    await session.execute(update(Card).where(Card.deck_id.is_(None)).values(deck_id=default_deck.id))


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, email: str, password_hash: str, is_admin: bool = False) -> User | None:
        if self._session.get_bind().dialect.name == "postgresql":
            await self._session.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": _REGISTRATION_LOCK_KEY})
        existing = (await self._session.execute(select(User).where(User.email == email))).scalars().first()
        if existing is not None:
            return None
        is_first_user = int((await self._session.execute(select(func.count()).select_from(User))).scalar_one()) == 0
        user = User(email=email, password_hash=password_hash, is_admin=is_admin)
        self._session.add(user)
        await self._session.flush()
        if is_first_user:
            await _claim_legacy_data(self._session, str(user.id))
        await self._session.commit()
        await self._session.refresh(user)
        return user

    async def get_by_email(self, email: str) -> User | None:
        return (await self._session.execute(select(User).where(User.email == email))).scalars().first()

    async def get_by_id(self, user_id: str) -> User | None:
        return (await self._session.execute(select(User).where(User.id == user_id))).scalars().first()

    async def set_is_admin(self, user_id: str, is_admin: bool) -> User | None:
        user = (await self._session.execute(select(User).where(User.id == user_id))).scalars().first()
        if user is None:
            return None
        user.is_admin = is_admin  # type: ignore[assignment]
        await self._session.commit()
        await self._session.refresh(user)
        return user

    async def update_support_language(self, user_id: str, language: str) -> User | None:
        user = (await self._session.execute(select(User).where(User.id == user_id))).scalars().first()
        if user is None:
            return None
        user.support_language = language  # type: ignore[assignment]
        await self._session.commit()
        await self._session.refresh(user)
        return user
