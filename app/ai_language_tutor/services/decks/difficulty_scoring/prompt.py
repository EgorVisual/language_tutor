from ai_language_tutor.languages.registry import (
    DEFAULT_SUPPORT_LANGUAGE,
    DEFAULT_LEARNING_LANGUAGE,
    language_display_name,
)


DIFFICULTY_SCORE_MIN = 1
DIFFICULTY_SCORE_MAX = 10


def _prompt_header(learning_language: str, support_language: str) -> str:
    learning = language_display_name(learning_language)
    support = language_display_name(support_language)
    return (
        f"You are a vocabulary advisor for {support}-speaking {learning} learners.\n"
        f"For each {learning} word or phrase below, rate on a scale from 1 to 10 how difficult it is "
        f"for a {support}-speaking learner to learn: 1 means trivial (known even to beginners), "
        "10 means very hard (rare, advanced vocabulary).\n"
        "Return ONLY a valid JSON array and nothing else - no markdown fences, no comments. "
        'Each element must be an object: {"word": "<the front text exactly as given>", '
        '"score": <integer between 1 and 10>}.\n\n'
        "Words to rate:\n"
    )


def build_difficulty_prompt(
    words: list[tuple[str, str]],
    learning_language: str = DEFAULT_LEARNING_LANGUAGE,
    support_language: str = DEFAULT_SUPPORT_LANGUAGE,
) -> str:
    lines = []
    for front, back in words:
        back_preview = (back or "").strip().replace("\n", " ")[:200]
        lines.append(f"- {front} | {back_preview}")
    return _prompt_header(learning_language, support_language) + "\n".join(lines)
