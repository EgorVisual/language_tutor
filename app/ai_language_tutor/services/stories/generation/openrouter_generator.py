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
    GeneratedSentence,
)


STORY_TEMPERATURE = 0.9
DEFAULT_MAX_ATTEMPTS = 3


class OpenRouterStoryGenerator(StoryGenerator):
    def __init__(self, model: str | None = None, max_attempts: int = DEFAULT_MAX_ATTEMPTS) -> None:
        self._model = model or (SETTINGS.OPENROUTER.DEFAULT_MODEL or "openrouter/free")
        self._max_attempts = max_attempts

    async def generate(self, request: StoryRequest) -> GeneratedStory | None:
        prompt = build_story_prompt(request)
        for _attempt in range(self._max_attempts):
            story = await self._generate_once(prompt, request.language)
            if story is not None:
                return story
        return None

    async def _generate_once(self, prompt: str, language: str) -> GeneratedStory | None:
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
                temperature=STORY_TEMPERATURE,
            )
        except Exception:  # noqa: BLE001
            logger.exception("Story generation request failed")
            return None

        raw = completion.choices[0].message.content if completion.choices else None
        return self._parse(raw or "")

    @staticmethod
    def _parse(raw: str) -> GeneratedStory | None:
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
        return GeneratedStory(title=title, sentences=sentences)
