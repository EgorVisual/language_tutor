from typing import Any

from ai_language_tutor.domain.story.model import StoryStatus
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
from ai_language_tutor.domain.repositories.story_quiz_question_count_repository import StoryQuizQuestionCountRepository


RECENT_TITLES_LIMIT = 5


class StoryDeckNotFoundError(Exception):
    pass


class StoryGenerationError(Exception):
    pass


class StoryPresetNotFoundError(Exception):
    pass


class StoryPresetLanguageMismatchError(Exception):
    pass


class StoryQuizNotAvailableError(Exception):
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
        quiz_question_count_repository: StoryQuizQuestionCountRepository | None = None,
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
        self._quiz_question_count_repository = quiz_question_count_repository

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

        question_count = 0
        if self._quiz_question_count_repository is not None:
            question_count = await self._quiz_question_count_repository.get_count(size)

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
            question_count=question_count,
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
            questions=[
                {"question": q.question, "options": q.options, "answer_index": q.answer_index}
                for q in generated.questions
            ],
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
        if self._activity_log_service is None:
            raise RuntimeError("activity_log_service is not configured")
        await self._activity_log_service.record_story_read(user_id, story.id)
        return {"story_id": story.id, "xp_gained": 0}

    async def submit_quiz(
        self,
        story_id: str,
        user_id: str,
        answers: list[dict[str, int]],
    ) -> dict[str, Any] | None:
        story = await self._story_repository.get_by_id_for_user(story_id, user_id)
        if story is None:
            return None
        questions = story.questions or []
        if not questions:
            raise StoryQuizNotAvailableError(story_id)

        answer_map: dict[int, int] = {}
        for answer in answers:
            question_index = answer.get("question_index")
            option_index = answer.get("option_index")
            if isinstance(question_index, int) and isinstance(option_index, int):
                answer_map[question_index] = option_index

        errors = 0
        for index, question in enumerate(questions):
            correct_index = question.get("answer_index")
            if index not in answer_map or answer_map[index] != correct_index:
                errors += 1

        passed = errors <= 1
        story_status = StoryStatus.PASSED if passed else StoryStatus.LEARNING
        story.status = story_status.value

        xp_gained = 0
        if passed:
            if self._gamification_service is None:
                raise RuntimeError("gamification_service is not configured")
            xp_gained = await self._gamification_service.award_story_read(user_id, story.id, story.size)
        else:
            await self._story_repository.save(story)

        return {
            "story_id": story.id,
            "passed": passed,
            "status": story_status.value,
            "errors": errors,
            "xp_gained": xp_gained,
        }

    async def delete_story(self, story_id: str, user_id: str) -> bool:
        story = await self._story_repository.get_by_id_for_user(story_id, user_id)
        if story is None:
            return False
        return await self._story_repository.delete(story_id)  # type: ignore[no-any-return]
