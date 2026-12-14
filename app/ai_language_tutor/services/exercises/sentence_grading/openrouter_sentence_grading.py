from core.config import SETTINGS
from core.log_config import logger
from core.openrouter import openrouter_client
from ai_language_tutor.services.decks.utils.llm_json import parse_json_object
from ai_language_tutor.services.exercises.sentence_grading.service import (
    MAX_ERRORS,
    PROMPT_VERSION,
    VALID_VERDICTS,
    SentenceGrade,
    SentenceGradingError,
    SentenceGradingService,
)


_SYSTEM_PROMPT = (
    "You are a strict English teacher grading a learner's sentence. "
    "Answer only with a JSON object containing verdict, hint, errors, rule, "
    "corrected_sentence and natural_variant."
)


def build_sentence_grading_prompt(word: str, sentence: str, hint_language: str) -> str:
    return (
        f"Word to use: {word}\n"
        f"Learner's sentence: {sentence}\n"
        f"Hint language: {hint_language}\n\n"
        "Judge whether the learner used the word correctly in a natural sentence. "
        "Respond with JSON only, in this exact shape:\n"
        '{"verdict": "correct" | "partial" | "incorrect", '
        '"hint": "short feedback in the hint language", '
        '"errors": ["first mistake", "second mistake"], '
        '"rule": "short grammar rule explanation in the hint language", '
        '"corrected_sentence": "the corrected sentence", '
        '"natural_variant": "a more natural way to say it" | null}\n'
        f'For verdict "correct" return empty "errors" and empty "rule". '
        f'For verdicts "partial" and "incorrect" list up to {MAX_ERRORS} mistakes in "errors". '
        'Always provide "corrected_sentence". Provide "natural_variant" only when a more natural '
        "formulation exists, otherwise null."
    )


def _normalize_errors(raw: object) -> tuple[str, ...]:
    if not isinstance(raw, list):
        return ()
    errors = [str(item).strip() for item in raw if str(item).strip()]
    return tuple(errors[:MAX_ERRORS])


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
        errors = _normalize_errors(payload.get("errors"))
        rule = str(payload.get("rule", "") or "").strip()
        corrected_sentence = str(payload.get("corrected_sentence", "") or "").strip()
        natural_variant_raw = payload.get("natural_variant")
        natural_variant = str(natural_variant_raw).strip() if natural_variant_raw else None
        return SentenceGrade(
            verdict=str(verdict),
            hint=hint,
            errors=errors,
            rule=rule,
            corrected_sentence=corrected_sentence,
            natural_variant=natural_variant,
        )
