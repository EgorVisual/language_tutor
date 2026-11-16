import random

from core.config import SETTINGS
from core.log_config import logger
from core.openrouter import openrouter_client
from ai_language_tutor.languages.registry import language_display_name
from ai_language_tutor.services.decks.utils.llm_json import parse_json_object
from ai_language_tutor.services.stories.generation.prompt import build_story_prompt
from ai_language_tutor.services.stories.generation.generator import (
    StoryRequest,
    GeneratedStory,
    StoryGenerator,
    GeneratedQuestion,
    GeneratedSentence,
)


DEFAULT_MAX_ATTEMPTS = 3


class OpenRouterStoryGenerator(StoryGenerator):
    def __init__(self, model: str | None = None, max_attempts: int = DEFAULT_MAX_ATTEMPTS) -> None:
        self._model = model or (SETTINGS.OPENROUTER.DEFAULT_MODEL or "openrouter/free")
        self._max_attempts = max_attempts

    async def generate(self, request: StoryRequest) -> GeneratedStory | None:
        prompt = build_story_prompt(request)
        for _attempt in range(self._max_attempts):
            story = await self._generate_once(prompt, request.language, request.question_count, request.temperature)
            if story is not None:
                return story
        return None

    async def _generate_once(
        self, prompt: str, language: str, question_count: int, temperature: float
    ) -> GeneratedStory | None:
        try:
            completion = await openrouter_client.chat.completions.create(
                model=self._model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a creative writer for language learners writing in "
                            f"{language_display_name(language)}. Return ONLY valid JSON."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=temperature,
            )
        except Exception:  # noqa: BLE001
            logger.exception("Story generation request failed")
            return None

        raw = completion.choices[0].message.content if completion.choices else None
        return self._parse(raw or "", question_count)

    @staticmethod
    def _parse(raw: str, question_count: int) -> GeneratedStory | None:
        payload = parse_json_object(raw)
        title = str(payload.get("title", "")).strip()
        if not title:
            return None
        raw_sentences = payload.get("sentences")
        if not isinstance(raw_sentences, list) or not raw_sentences:
            return None
        sentences: list[GeneratedSentence] = []
        for item in raw_sentences:
            if not isinstance(item, dict):
                return None
            text = str(item.get("text", "")).strip()
            translation = str(item.get("translation", "")).strip()
            if not text or not translation:
                return None
            sentences.append(GeneratedSentence(text=text, translation=translation))

        questions = OpenRouterStoryGenerator._parse_questions(payload.get("questions"), question_count)
        if questions is None:
            return None
        return GeneratedStory(title=title, sentences=sentences, questions=questions)

    @staticmethod
    def _parse_questions(raw_questions: object, question_count: int) -> list[GeneratedQuestion] | None:
        if question_count <= 0:
            return []
        if not isinstance(raw_questions, list) or len(raw_questions) != question_count:
            return None
        questions: list[GeneratedQuestion] = []
        for item in raw_questions:
            if not isinstance(item, dict):
                return None
            question = str(item.get("question", "")).strip()
            options = item.get("options")
            if not question or not isinstance(options, list) or len(options) != 4:
                return None
            cleaned_options = [str(option).strip() for option in options]
            if any(not option for option in cleaned_options):
                return None
            answer_index = item.get("answer_index")
            if not isinstance(answer_index, int) or answer_index not in (0, 1, 2, 3):
                return None
            shuffled_options, shuffled_index = OpenRouterStoryGenerator._shuffle_options(cleaned_options, answer_index)
            questions.append(
                GeneratedQuestion(question=question, options=shuffled_options, answer_index=shuffled_index)
            )
        return questions

    @staticmethod
    def _shuffle_options(options: list[str], answer_index: int) -> tuple[list[str], int]:
        correct = options[answer_index]
        distractors = [option for index, option in enumerate(options) if index != answer_index]
        random.shuffle(distractors)
        position = random.randint(0, len(options) - 1)  # noqa: S311
        shuffled = distractors.copy()
        shuffled.insert(position, correct)
        return shuffled, position
