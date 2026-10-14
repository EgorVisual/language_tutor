from datetime import datetime

from core.database import engine
from sqlalchemy.orm import Session as OrmSession
from sqlalchemy.engine import Engine

from ..models.user import User
from ..models.session import Session as SessionModel


class SessionRepository:
    def __init__(self, db_engine: Engine | None = None) -> None:
        self._engine = db_engine or engine

    def create(self, token_hash: str, user_id: str, expires_at: datetime, user_agent: str | None) -> None:
        with OrmSession(self._engine) as session:
            session.add(
                SessionModel(
                    token_hash=token_hash,
                    user_id=user_id,
                    expires_at=expires_at,
                    user_agent=user_agent,
                )
            )
            session.commit()

    def get_valid_by_token(self, token_hash: str, now: datetime) -> SessionModel | None:
        with OrmSession(self._engine) as session:
            return (
                session.query(SessionModel)
                .join(User, User.id == SessionModel.user_id)
                .filter(
                    SessionModel.token_hash == token_hash,
                    SessionModel.expires_at > now,
                    User.is_active.is_(True),
                )
                .first()
            )

    def delete_by_token(self, token_hash: str) -> bool:
        with OrmSession(self._engine) as session:
            deleted = (
                session.query(SessionModel)
                .filter(SessionModel.token_hash == token_hash)
                .delete(synchronize_session=False)
            )
            session.commit()
            return deleted > 0
