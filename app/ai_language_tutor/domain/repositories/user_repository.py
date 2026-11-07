from sqlalchemy import text
from core.database import engine
from sqlalchemy.orm import Session
from sqlalchemy.engine import Engine

from ..card import Card
from ..deck import DEFAULT_DECK_NAME, Deck
from ..user import User
from ..conversation import Conversation


_REGISTRATION_LOCK_KEY = 918273645


def _claim_legacy_data(session: Session, user_id: str) -> None:
    session.query(Conversation).filter(Conversation.user_id.is_(None)).update(
        {Conversation.user_id: user_id}, synchronize_session=False
    )
    session.query(Deck).filter(Deck.user_id.is_(None)).update({Deck.user_id: user_id}, synchronize_session=False)

    default_deck = session.query(Deck).filter(Deck.user_id == user_id, Deck.name == DEFAULT_DECK_NAME).first()
    if default_deck is None:
        default_deck = Deck(user_id=user_id, name=DEFAULT_DECK_NAME)
        session.add(default_deck)
        session.flush()

    session.query(Card).filter(Card.deck_id.is_(None)).update(
        {Card.deck_id: default_deck.id}, synchronize_session=False
    )


class UserRepository:
    def __init__(self, db_engine: Engine | None = None) -> None:
        self._engine = db_engine or engine

    def create(self, email: str, password_hash: str, is_admin: bool = False) -> User | None:
        with Session(self._engine) as session:
            if self._engine.dialect.name == "postgresql":
                session.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": _REGISTRATION_LOCK_KEY})
            if session.query(User).filter(User.email == email).first() is not None:
                return None
            is_first_user = session.query(User).count() == 0
            user = User(email=email, password_hash=password_hash, is_admin=is_admin)
            session.add(user)
            session.flush()
            if is_first_user:
                _claim_legacy_data(session, str(user.id))
            session.commit()
            session.refresh(user)
            return user

    def get_by_email(self, email: str) -> User | None:
        with Session(self._engine) as session:
            return session.query(User).filter(User.email == email).first()

    def get_by_id(self, user_id: str) -> User | None:
        with Session(self._engine) as session:
            return session.query(User).filter(User.id == user_id).first()

    def set_is_admin(self, user_id: str, is_admin: bool) -> User | None:
        with Session(self._engine) as session:
            user = session.query(User).filter(User.id == user_id).first()
            if user is None:
                return None
            user.is_admin = is_admin  # type: ignore[assignment]
            session.commit()
            session.refresh(user)
            return user

    def update_support_language(self, user_id: str, language: str) -> User | None:
        with Session(self._engine) as session:
            user = session.query(User).filter(User.id == user_id).first()
            if user is None:
                return None
            user.support_language = language  # type: ignore[assignment]
            session.commit()
            session.refresh(user)
            return user
