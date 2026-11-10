from core.config import SETTINGS
from core.log_config import logger
from core.openrouter import openrouter_client
from ai_language_tutor.languages.registry import (
    DEFAULT_SUPPORT_LANGUAGE,
    DEFAULT_LEARNING_LANGUAGE,
)
from ai_language_tutor.services.decks.utils.llm_json import parse_json_array
from ai_language_tutor.services.decks.difficulty_scoring.prompt import (
    DIFFICULTY_SCORE_MAX,
    DIFFICULTY_SCORE_MIN,
    build_difficulty_prompt,
)
from ai_language_tutor.services.decks.difficulty_scoring.scorer import (
    ScoredWord,
    DifficultyScorer,
)


class OpenRouterDifficultyScorer(DifficultyScorer):
    def __init__(self, model: str | None = None) -> None:
        self._model = model or (SETTINGS.OPENROUTER.DEFAULT_MODEL or "openrouter/free")

    async def score_batch(
        self,
        words: list[tuple[str, str]],
        learning_language: str = DEFAULT_LEARNING_LANGUAGE,
        support_language: str = DEFAULT_SUPPORT_LANGUAGE,
    ) -> list[ScoredWord]:
        if not words:
            return []
        prompt = build_difficulty_prompt(words, learning_language, support_language)
        try:
            completion = await openrouter_client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": "You are a precise JSON-returning assistant."},
                    {"role": "user", "content": prompt},
                ],
            )
        except Exception:  # noqa: BLE001
            logger.exception("Difficulty scoring failed for batch of %d words", len(words))
            return []

        raw = completion.choices[0].message.content if completion.choices else None
        items = parse_json_array(raw or "")
        return [self._to_scored_word(item) for item in items if self._to_scored_word(item) is not None]

    def _to_scored_word(self, item: object) -> ScoredWord | None:
        if not isinstance(item, dict):
            return None
        word = str(item.get("word", "")).strip()
        if not word:
            return None
        score_value = item.get("score")
        if score_value is None:
            return None
        try:
            score = int(score_value)
        except (TypeError, ValueError):
            return None
        return ScoredWord(word=word, score=max(DIFFICULTY_SCORE_MIN, min(DIFFICULTY_SCORE_MAX, score)))
