from unittest.mock import Mock, AsyncMock

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session
from sqlalchemy.engine import Engine
from ai_language_tutor.domain.deck import Deck
from ai_language_tutor.domain.user import User
from ai_language_tutor.domain.story_preset import StoryPreset
from ai_language_tutor.services.stories.service import (
    StoryService,
    StoryPresetNotFoundError,
    StoryPresetLanguageMismatchError,
)
from ai_language_tutor.domain.repositories.story_repository import StoryRepository
from ai_language_tutor.services.stories.generation.generator import GeneratedStory, GeneratedSentence
from ai_language_tutor.domain.repositories.story_preset_repository import StoryPresetRepository


def _create_deck(db_engine: Engine, language: str = "en", user_id: str = "u1") -> int:
    with db_engine.begin() as conn:
        result = conn.execute(Deck.__table__.insert().values(name="Stories", language=language, user_id=user_id))
        return int(result.inserted_primary_key[0])


def _create_preset(
    db_engine: Engine,
    name: str,
    prompt: str,
    language: str = "en",
    is_system: bool = False,
    user_id: str | None = "u1",
) -> StoryPreset:
    with Session(db_engine) as session:
        preset = StoryPreset(
            name=name,
            prompt=prompt,
            language=language,
            is_system=is_system,
            user_id=user_id,
        )
        session.add(preset)
        session.commit()
        session.refresh(preset)
        return preset


def _build_service(db_engine: Engine, deck_id: int, deck_language: str = "en") -> tuple[StoryService, AsyncMock]:
    deck_repo = Mock()
    deck_repo.get_by_id.return_value = Mock(id=deck_id, language=deck_language)
    card_repo = Mock()
    card_repo.fetch_all.return_value = []
    generator = AsyncMock()
    generator.generate.return_value = GeneratedStory(
        title="The Lighthouse",
        sentences=[GeneratedSentence(text="A storm came.", translation="Пришла буря.")],
    )
    service = StoryService(
        story_repository=StoryRepository(db_engine),
        card_repository=card_repo,
        deck_repository=deck_repo,
        preset_repository=StoryPresetRepository(db_engine),
        generator=generator,
        card_service=Mock(),
        translator=AsyncMock(),
    )
    return service, generator


async def test_generate_with_preset_applies_instruction_and_saves_id(db_engine: Engine) -> None:
    deck_id = _create_deck(db_engine)
    preset = _create_preset(db_engine, "Past tenses", "Use past tenses everywhere.")
    service, generator = _build_service(db_engine, deck_id)

    result = await service.generate(deck_id, "u1", "medium", 3, "ru", preset_id=preset.id)

    request = generator.generate.call_args.args[0]
    assert request.preset_instruction == "Use past tenses everywhere."
    assert result["preset_id"] == preset.id


async def test_generate_with_unknown_preset_returns_404(db_engine: Engine) -> None:
    deck_id = _create_deck(db_engine)
    service, _ = _build_service(db_engine, deck_id)

    with pytest.raises(StoryPresetNotFoundError):
        await service.generate(deck_id, "u1", "medium", 3, "ru", preset_id=999)


async def test_generate_with_foreign_preset_returns_404(db_engine: Engine) -> None:
    deck_id = _create_deck(db_engine)
    preset = _create_preset(db_engine, "Foreign", "Prompt.", user_id="other-user")
    service, _ = _build_service(db_engine, deck_id)

    with pytest.raises(StoryPresetNotFoundError):
        await service.generate(deck_id, "u1", "medium", 3, "ru", preset_id=preset.id)


async def test_generate_with_preset_of_other_language_returns_422(db_engine: Engine) -> None:
    deck_id = _create_deck(db_engine)
    preset = _create_preset(db_engine, "Spanish focus", "Use subjunctive.", language="es")
    service, _ = _build_service(db_engine, deck_id, deck_language="en")

    with pytest.raises(StoryPresetLanguageMismatchError):
        await service.generate(deck_id, "u1", "medium", 3, "ru", preset_id=preset.id)


async def test_deleting_preset_nulls_story_reference(db_engine: Engine) -> None:
    with db_engine.connect() as conn:
        conn.execute(text("PRAGMA foreign_keys = ON"))
    with db_engine.begin() as conn:
        conn.execute(
            User.__table__.insert().values(id="u1", email="u1@example.com", password_hash="x")  # noqa: S106
        )
    deck_id = _create_deck(db_engine)
    preset = _create_preset(db_engine, "Past tenses", "Use past tenses.")
    service, _ = _build_service(db_engine, deck_id)

    generated = await service.generate(deck_id, "u1", "medium", 3, "ru", preset_id=preset.id)
    story_id = generated["id"]

    repository = StoryPresetRepository(db_engine)
    assert repository.delete(preset.id) is True

    story_repository = StoryRepository(db_engine)
    story = story_repository.get_by_id(story_id)
    assert story is not None
    assert story.preset_id is None
