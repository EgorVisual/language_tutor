
from core.database import engine
from sqlalchemy.orm import Session
from sqlalchemy.engine import Engine

from ..models.deck import Deck
from ..models.story import Story


class StoryRepository:
    def __init__(self, db_engine: Engine | None = None) -> None:
        self._engine = db_engine or engine

    def create(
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
    ) -> Story:
        with Session(self._engine) as session:
            story = Story(
                deck_id=deck_id,
                title=title,
                size=size,
                level=level,
                sentences=sentences,
                target_words=target_words,
                language=language,
                translation_language=translation_language,
                genre=genre,
                genre_custom=genre_custom,
            )
            session.add(story)
            session.commit()
            session.refresh(story)
            return story

    def get_by_id(self, story_id: str) -> Story | None:
        with Session(self._engine) as session:
            return session.query(Story).filter(Story.id == story_id).first()

    def get_by_id_for_user(self, story_id: str, user_id: str) -> Story | None:
        with Session(self._engine) as session:
            return (
                session.query(Story)
                .join(Deck, Story.deck_id == Deck.id)
                .filter(Story.id == story_id, Deck.user_id == user_id)
                .first()
            )

    def fetch_by_deck(self, deck_id: int) -> list[Story]:
        with Session(self._engine) as session:
            return (
                session.query(Story)
                .filter(Story.deck_id == deck_id)
                .order_by(Story.created_at.desc())
                .all()
            )

    def fetch_recent_titles(self, deck_id: int, limit: int = 5) -> list[str]:
        with Session(self._engine) as session:
            rows = (
                session.query(Story.title)
                .filter(Story.deck_id == deck_id)
                .order_by(Story.created_at.desc())
                .limit(limit)
                .all()
            )
            return [row[0] for row in rows]

    def delete(self, story_id: str) -> bool:
        with Session(self._engine) as session:
            story = session.query(Story).filter(Story.id == story_id).first()
            if story is None:
                return False
            session.delete(story)
            session.commit()
            return True
