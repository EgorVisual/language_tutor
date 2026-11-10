from typing import Any
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..card import Card
from ..deck import (
    DEFAULT_DECK_NAME as DEFAULT_DECK_NAME,
    DEFAULT_DECK_LANGUAGE as DEFAULT_DECK_LANGUAGE,
    Deck,
)


class DeckRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def _get_or_create(self, user_id: str, name: str, language: str) -> Deck:
        deck = (
            (
                await self._session.execute(
                    select(Deck).where(Deck.user_id == user_id, Deck.name == name, Deck.language == language)
                )
            )
            .scalars()
            .first()
        )
        if deck is None:
            deck = Deck(user_id=user_id, name=name, language=language)
            self._session.add(deck)
            await self._session.commit()
            await self._session.refresh(deck)
        return deck

    async def get_or_create_default_for_language(self, user_id: str, language: str) -> Deck:
        return await self._get_or_create(user_id, DEFAULT_DECK_NAME, language)

    async def get_or_create_default(self, user_id: str) -> Deck:
        return await self.get_or_create_default_for_language(user_id, DEFAULT_DECK_LANGUAGE)

    async def create(self, user_id: str, name: str, language: str = DEFAULT_DECK_LANGUAGE) -> Deck:
        deck = Deck(user_id=user_id, name=name, language=language)
        self._session.add(deck)
        await self._session.commit()
        await self._session.refresh(deck)
        return deck

    async def get_by_id(self, deck_id: int, user_id: str | None = None) -> Deck | None:
        query = select(Deck).where(Deck.id == deck_id)
        if user_id is not None:
            query = query.where(Deck.user_id == user_id)
        return (await self._session.execute(query)).scalars().first()

    async def fetch_all(self, user_id: str) -> list[Deck]:
        result = await self._session.execute(select(Deck).where(Deck.user_id == user_id).order_by(Deck.created_at))
        return list(result.scalars().all())

    async def fetch_with_stats(self, user_id: str, now: datetime) -> list[tuple[Deck, int, int, Any, int, int]]:
        result: list[tuple[Deck, int, int, Any, int, int]] = []
        decks = (
            (await self._session.execute(select(Deck).where(Deck.user_id == user_id).order_by(Deck.created_at)))
            .scalars()
            .all()
        )
        for deck in decks:
            total = int(
                (
                    await self._session.execute(select(func.count()).select_from(Card).where(Card.deck_id == deck.id))
                ).scalar_one()
            )
            due = int(
                (
                    await self._session.execute(
                        select(func.count()).select_from(Card).where(Card.deck_id == deck.id, Card.due_at <= now)
                    )
                ).scalar_one()
            )
            avg_difficulty = (
                await self._session.execute(
                    select(func.avg(Card.difficulty)).where(Card.deck_id == deck.id, Card.difficulty.isnot(None))
                )
            ).scalar()
            scored = int(
                (
                    await self._session.execute(
                        select(func.count())
                        .select_from(Card)
                        .where(Card.deck_id == deck.id, Card.difficulty.isnot(None))
                    )
                ).scalar_one()
            )
            unscored = total - scored
            result.append((deck, total, due, avg_difficulty, scored, unscored))
        return result

    async def rename(self, deck_id: int, user_id: str, name: str) -> bool:
        deck = (
            (await self._session.execute(select(Deck).where(Deck.id == deck_id, Deck.user_id == user_id)))
            .scalars()
            .first()
        )
        if deck is None:
            return False
        deck.name = name  # type: ignore[assignment]
        await self._session.commit()
        return True

    async def count_cards(self, deck_id: int) -> int:
        result = await self._session.execute(select(func.count()).select_from(Card).where(Card.deck_id == deck_id))
        return int(result.scalar_one())

    async def update_language(self, deck_id: int, user_id: str, language: str) -> bool:
        deck = (
            (await self._session.execute(select(Deck).where(Deck.id == deck_id, Deck.user_id == user_id)))
            .scalars()
            .first()
        )
        if deck is None:
            return False
        deck.language = language  # type: ignore[assignment]
        await self._session.commit()
        return True

    async def delete(self, deck_id: int, user_id: str) -> bool:
        deck = (
            (await self._session.execute(select(Deck).where(Deck.id == deck_id, Deck.user_id == user_id)))
            .scalars()
            .first()
        )
        if deck is None:
            return False
        await self._session.delete(deck)
        await self._session.commit()
        return True
