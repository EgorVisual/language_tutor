from typing import Any

from ai_language_tutor.languages.registry import DEFAULT_LEARNING_LANGUAGE
from ai_language_tutor.services.cards.service import CardService
from ai_language_tutor.services.activity.service import ActivityLogService
from ai_language_tutor.services.stories.selection import select_target_words
from ai_language_tutor.services.gamification.service import GamificationService
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository
from ai_language_tutor.services.stories.generation.variety import GENRE_PROMPTS, pick_variety
from ai_language_tutor.domain.repositories.story_repository import StoryRepository
from ai_language_tutor.services.decks.translation.translator import WordTranslator
from ai_language_tutor.services.stories.generation.generator import StoryRequest, StoryGenerator
from ai_language_tutor.services.stories.mappers.story_mapper import story_to_dict, story_summary_to_dict
from ai_language_tutor.domain.repositories.story_preset_repository import StoryPresetRepository


RECENT_TITLES_LIMIT = 5


class StoryDeckNotFoundError(Exception):
    pass


class StoryGenerationError(Exception):
    pass


class StoryPresetNotFoundError(Exception):
    pass


class StoryPresetLanguageMismatchError(Exception):
    pass


class StoryService:
    def __init__(
        self,
        story_repository: StoryRepository,
        card_repository: CardRepository,
        deck_repository: DeckRepository,
        preset_repository: StoryPresetRepository,
        generator: StoryGenerator,
        card_service: CardService,
        translator: WordTranslator,
        gamification_service: GamificationService | None = None,
        activity_log_service: ActivityLogService | None = None,
    ) -> None:
        self._story_repository = story_repository
        self._card_repository = card_repository
        self._deck_repository = deck_repository
        self._preset_repository = preset_repository
        self._generator = generator
        self._card_service = card_service
        self._translator = translator
        self._gamification_service = gamification_service
        self._activity_log_service = activity_log_service

    async def generate(
        self,
        deck_id: int,
        user_id: str,
        size: str,
        level: int,
        support_language: str,
        genre: str | None = None,
        genre_custom: str | None = None,
        preset_id: int | None = None,
    ) -> dict[str, Any]:
        deck = await self._deck_repository.get_by_id(deck_id, user_id)
        if deck is None:
            raise StoryDeckNotFoundError(deck_id)

        language = deck.language or DEFAULT_LEARNING_LANGUAGE
        preset_instruction = ""
        if preset_id is not None:
            preset = await self._preset_repository.get_by_id_for_user(preset_id, user_id)
            if preset is None:
                raise StoryPresetNotFoundError(preset_id)
            if preset.language != language:
                raise StoryPresetLanguageMismatchError(preset_id)
            preset_instruction = preset.prompt

        cards = await self._card_repository.fetch_all(deck_id)
        target_words = select_target_words(cards, size)
        recent_titles = await self._story_repository.fetch_recent_titles(deck_id, RECENT_TITLES_LIMIT)
        picked_genre, setting, tone = pick_variety()

        custom_theme = ""
        if genre == "custom" and genre_custom and genre_custom.strip():
            picked_genre = "custom"
            custom_theme = genre_custom.strip()
        elif genre is not None and genre in GENRE_PROMPTS:
            picked_genre = genre

        request = StoryRequest(
            level=level,
            size=size,
            target_words=target_words,
            recent_titles=recent_titles,
            genre=picked_genre,
            genre_custom=custom_theme,
            setting=setting,
            tone=tone,
            preset_instruction=preset_instruction,
            language=language,
            translation_language=support_language,
        )
        generated = await self._generator.generate(request)
        if generated is None:
            raise StoryGenerationError(deck_id)

        story = await self._story_repository.create(
            deck_id=deck_id,
            title=generated.title,
            size=size,
            level=level,
            sentences=[{"text": s.text, "translation": s.translation} for s in generated.sentences],
            target_words=target_words,
            language=language,
            translation_language=support_language,
            genre=picked_genre,
            genre_custom=custom_theme or None,
            preset_id=preset_id,
        )
        return story_to_dict(story)  # type: ignore[no-any-return]

    async def list_stories(self, deck_id: int, user_id: str) -> list[dict[str, Any]]:
        if await self._deck_repository.get_by_id(deck_id, user_id) is None:
            raise StoryDeckNotFoundError(deck_id)
        return [story_summary_to_dict(story) for story in await self._story_repository.fetch_by_deck(deck_id)]

    async def get_story(self, story_id: str, user_id: str) -> dict[str, Any] | None:
        story = await self._story_repository.get_by_id_for_user(story_id, user_id)
        if story is None:
            return None
        return story_to_dict(story)  # type: ignore[no-any-return]

    async def complete_story(self, story_id: str, user_id: str) -> dict[str, Any] | None:
        story = await self._story_repository.get_by_id_for_user(story_id, user_id)
        if story is None:
            return None
        if self._gamification_service is None:
            raise RuntimeError("gamification_service is not configured")
        if self._activity_log_service is None:
            raise RuntimeError("activity_log_service is not configured")
        xp_gained = await self._gamification_service.award_story_read(user_id, story.id, story.size)
        await self._activity_log_service.record_story_read(user_id, story.id)
        return {"story_id": story.id, "xp_gained": xp_gained}

    async def delete_story(self, story_id: str, user_id: str) -> bool:
        story = await self._story_repository.get_by_id_for_user(story_id, user_id)
        if story is None:
            return False
        return await self._story_repository.delete(story_id)  # type: ignore[no-any-return]
