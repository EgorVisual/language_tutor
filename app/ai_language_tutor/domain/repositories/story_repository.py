from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..deck import Deck
from ..story import Story


class StoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        deck_id: int,
        title: str,
        size: str,
        level: int,
        sentences: list[dict[str, str]],
        target_words: list[str],
        language: str,
        translation_language: str,
        genre: str | None = None,
        genre_custom: str | None = None,
        preset_id: int | None = None,
        questions: list[dict[str, object]] | None = None,
    ) -> Story:
        story = Story(
            deck_id=deck_id,
            title=title,
            size=size,
            level=level,
            sentences=sentences,
            target_words=target_words,
            questions=questions or [],
            language=language,
            translation_language=translation_language,
            genre=genre,
            genre_custom=genre_custom,
            preset_id=preset_id,
        )
        self._session.add(story)
        await self._session.commit()
        await self._session.refresh(story)
        return story

    async def get_by_id(self, story_id: str) -> Story | None:
        return (await self._session.execute(select(Story).where(Story.id == story_id))).scalars().first()

    async def get_by_id_for_user(self, story_id: str, user_id: str) -> Story | None:
        return (
            (
                await self._session.execute(
                    select(Story)
                    .join(Deck, Story.deck_id == Deck.id)
                    .where(Story.id == story_id, Deck.user_id == user_id)
                )
            )
            .scalars()
            .first()
        )

    async def fetch_by_deck(self, deck_id: int) -> list[Story]:
        result = await self._session.execute(
            select(Story).where(Story.deck_id == deck_id).order_by(Story.created_at.desc())
        )
        return list(result.scalars().all())

    async def fetch_recent_titles(self, deck_id: int, limit: int = 5) -> list[str]:
        result = await self._session.execute(
            select(Story.title).where(Story.deck_id == deck_id).order_by(Story.created_at.desc()).limit(limit)
        )
        return [row[0] for row in result.all()]

    async def delete(self, story_id: str) -> bool:
        story = (await self._session.execute(select(Story).where(Story.id == story_id))).scalars().first()
        if story is None:
            return False
        await self._session.delete(story)
        await self._session.commit()
        return True

    async def save(self, story: Story) -> Story:
        self._session.add(story)
        await self._session.commit()
        await self._session.refresh(story)
        return story
