from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..user import User
from ..session import Session as SessionModel


class SessionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, token_hash: str, user_id: str, expires_at: datetime, user_agent: str | None) -> None:
        self._session.add(
            SessionModel(
                token_hash=token_hash,
                user_id=user_id,
                expires_at=expires_at,
                user_agent=user_agent,
            )
        )
        await self._session.commit()

    async def get_valid_by_token(self, token_hash: str, now: datetime) -> SessionModel | None:
        return (
            (
                await self._session.execute(
                    select(SessionModel)
                    .join(User, User.id == SessionModel.user_id)
                    .where(
                        SessionModel.token_hash == token_hash,
                        SessionModel.expires_at > now,
                        User.is_active.is_(True),
                    )
                )
            )
            .scalars()
            .first()
        )

    async def delete_by_token(self, token_hash: str) -> bool:
        result = await self._session.execute(delete(SessionModel).where(SessionModel.token_hash == token_hash))
        await self._session.commit()
        return result.rowcount > 0
