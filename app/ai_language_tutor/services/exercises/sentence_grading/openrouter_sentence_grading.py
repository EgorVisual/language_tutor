from core.config import SETTINGS
from core.log_config import logger
from core.openrouter import openrouter_client
from ai_language_tutor.services.decks.utils.llm_json import parse_json_object
from ai_language_tutor.services.exercises.sentence_grading.service import (
    PROMPT_VERSION,
    VALID_VERDICTS,
    SentenceGrade,
    SentenceGradingError,
    SentenceGradingService,
)


_SYSTEM_PROMPT = "You are a strict English teacher grading a learner's sentence. Answer only with a JSON object."


def build_sentence_grading_prompt(word: str, sentence: str, hint_language: str) -> str:
    return (
        f"Word to use: {word}\n"
        f"Learner's sentence: {sentence}\n"
        f"Hint language: {hint_language}\n\n"
        "Judge whether the learner used the word correctly in a natural sentence. "
        'Respond with JSON only: {"verdict": "correct" | "partial" | "incorrect", '
        '"hint": "short feedback in the hint language"}.'
    )


class OpenRouterSentenceGradingService(SentenceGradingService):
    def __init__(self, model: str | None = None) -> None:
        self._model = model or (SETTINGS.OPENROUTER.DEFAULT_MODEL or "openrouter/free")

    async def grade(self, word: str, sentence: str, hint_language: str) -> SentenceGrade:
        prompt = build_sentence_grading_prompt(word, sentence, hint_language)
        try:
            completion = await openrouter_client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=SETTINGS.OPENROUTER.DEFAULT_TEMPERATURE,
                max_tokens=SETTINGS.OPENROUTER.DEFAULT_MAX_TOKENS,
            )
        except Exception as exc:
            logger.exception("Sentence grading failed (prompt %s)", PROMPT_VERSION)
            raise SentenceGradingError("sentence grading failed") from exc

        raw = completion.choices[0].message.content if completion.choices else None
        payload = parse_json_object(raw or "")
        verdict = payload.get("verdict")
        if verdict not in VALID_VERDICTS:
            raise SentenceGradingError("invalid verdict in sentence grading response")
        hint = str(payload.get("hint", "") or "").strip()
        return SentenceGrade(verdict=str(verdict), hint=hint)
