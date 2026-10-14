from datetime import datetime, timezone

from sqlalchemy import Column, String, DateTime, ForeignKey
from core.database import Base
from sqlalchemy.orm import relationship


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Session(Base):
    __tablename__ = "sessions"

    token_hash = Column(String, primary_key=True)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_now)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    user_agent = Column(String, nullable=True)

    user = relationship("User", back_populates="sessions")
