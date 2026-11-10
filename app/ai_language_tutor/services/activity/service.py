from typing import Any
from datetime import date

from sqlalchemy import select
from core.log_config import logger
from core.time_utils import today_msk
from sqlalchemy.ext.asyncio import AsyncSession
from ai_language_tutor.domain.activity import (
    EVENT_STORY_READ,
    EVENT_CARD_REVIEW,
    ActivityEvent,
)


class ActivityLogService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def record_card_review(self, user_id: str, card_id: int, grade: str) -> None:
        await self._record(user_id, EVENT_CARD_REVIEW, str(card_id), {"grade": grade})

    async def record_story_read(self, user_id: str, story_id: str) -> None:
        await self._record(user_id, EVENT_STORY_READ, story_id, {})

    async def _record(self, user_id: str, event_type: str, entity_id: str, payload: dict[str, Any]) -> None:
        try:
            self._session.add(
                ActivityEvent(
                    user_id=user_id,
                    event_type=event_type,
                    entity_id=entity_id,
                    payload=payload,
                    msk_date=today_msk(),
                )
            )
            await self._session.commit()
        except Exception:  # noqa: BLE001
            await self._session.rollback()
            logger.exception("Failed to record activity event of type %s", event_type)

    async def list_events(
        self,
        user_id: str,
        event_type: str | None = None,
        msk_date_from: date | None = None,
        msk_date_to: date | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        query = select(ActivityEvent).where(ActivityEvent.user_id == user_id)
        if event_type is not None:
            query = query.where(ActivityEvent.event_type == event_type)
        if msk_date_from is not None:
            query = query.where(ActivityEvent.msk_date >= msk_date_from)
        if msk_date_to is not None:
            query = query.where(ActivityEvent.msk_date <= msk_date_to)
        result = await self._session.execute(
            query.order_by(ActivityEvent.created_at.desc()).offset(offset).limit(limit)
        )
        return [self._to_dict(event) for event in result.scalars().all()]

    @staticmethod
    def _to_dict(event: ActivityEvent) -> dict[str, Any]:
        return {
            "id": event.id,
            "event_type": event.event_type,
            "entity_id": event.entity_id,
            "payload": event.payload or {},
            "msk_date": event.msk_date.isoformat(),
            "created_at": event.created_at.isoformat(),
        }
