from sqlalchemy import or_
from core.database import engine
from sqlalchemy.orm import Session
from sqlalchemy.engine import Engine

from ..models.story_preset import StoryPreset


class StoryPresetRepository:
    def __init__(self, db_engine: Engine | None = None) -> None:
        self._engine = db_engine or engine

    def fetch_for_language(self, language: str, user_id: str) -> list[StoryPreset]:
        with Session(self._engine) as session:
            return (
                session.query(StoryPreset)
                .filter(
                    StoryPreset.language == language,
                    or_(StoryPreset.is_system.is_(True), StoryPreset.user_id == user_id),
                )
                .order_by(StoryPreset.is_system.desc(), StoryPreset.created_at.desc())
                .all()
            )

    def get_by_id(self, preset_id: int) -> StoryPreset | None:
        with Session(self._engine) as session:
            return session.query(StoryPreset).filter(StoryPreset.id == preset_id).first()

    def get_by_id_for_user(self, preset_id: int, user_id: str) -> StoryPreset | None:
        with Session(self._engine) as session:
            return (
                session.query(StoryPreset)
                .filter(
                    StoryPreset.id == preset_id,
                    or_(StoryPreset.is_system.is_(True), StoryPreset.user_id == user_id),
                )
                .first()
            )

    def create(self, user_id: str, name: str, prompt: str, language: str) -> StoryPreset:
        with Session(self._engine) as session:
            preset = StoryPreset(
                user_id=user_id,
                name=name,
                prompt=prompt,
                language=language,
                is_system=False,
            )
            session.add(preset)
            session.commit()
            session.refresh(preset)
            return preset

    def update(self, preset_id: int, name: str, prompt: str) -> StoryPreset | None:
        with Session(self._engine) as session:
            preset = session.query(StoryPreset).filter(StoryPreset.id == preset_id).first()
            if preset is None:
                return None
            preset.name = name  # type: ignore[assignment]
            preset.prompt = prompt  # type: ignore[assignment]
            session.commit()
            session.refresh(preset)
            return preset

    def delete(self, preset_id: int) -> bool:
        with Session(self._engine) as session:
            preset = session.query(StoryPreset).filter(StoryPreset.id == preset_id).first()
            if preset is None:
                return False
            session.delete(preset)
            session.commit()
            return True
