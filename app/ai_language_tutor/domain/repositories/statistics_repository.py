from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..card import Card
from ..deck import Deck
from ..activity import EVENT_STORY_READ, ActivityEvent
from ..conversation import Message, Conversation
from ..gamification import XpEvent


class StatisticsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def count_chat(self, user_id: str) -> dict[str, int]:
        dialogues = int(
            (
                await self._session.execute(
                    select(func.count()).select_from(Conversation).where(Conversation.user_id == user_id)
                )
            ).scalar_one()
        )
        messages = int(
            (
                await self._session.execute(
                    select(func.count())
                    .select_from(Message)
                    .join(Conversation, Message.conversation_id == Conversation.id)
                    .where(Conversation.user_id == user_id)
                )
            ).scalar_one()
        )
        return {"dialogues": dialogues, "messages": messages}

    async def sum_card_reviews(self, user_id: str) -> int:
        result = await self._session.execute(
            select(func.coalesce(func.sum(Card.review_count), 0))
            .select_from(Card)
            .join(Deck, Card.deck_id == Deck.id)
            .where(Deck.user_id == user_id)
        )
        return int(result.scalar() or 0)

    async def count_stories_read(self, user_id: str) -> int:
        result = await self._session.execute(
            select(func.count(func.distinct(ActivityEvent.entity_id))).where(
                ActivityEvent.user_id == user_id,
                ActivityEvent.event_type == EVENT_STORY_READ,
            )
        )
        return int(result.scalar() or 0)

    async def xp_by_day(self, user_id: str, start: date | None = None) -> list[tuple[date, int]]:
        query = (
            select(XpEvent.msk_date, func.coalesce(func.sum(XpEvent.xp_amount), 0))
            .where(XpEvent.user_id == user_id)
            .group_by(XpEvent.msk_date)
            .order_by(XpEvent.msk_date)
        )
        if start is not None:
            query = query.where(XpEvent.msk_date >= start)
        result = await self._session.execute(query)
        return [(row.msk_date, int(row[1])) for row in result.all()]
