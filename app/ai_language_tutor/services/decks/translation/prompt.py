from ai_language_tutor.languages.registry import (
    DEFAULT_SUPPORT_LANGUAGE,
    DEFAULT_LEARNING_LANGUAGE,
    language_display_name,
)


def _prompt_header(source_language: str, target_language: str) -> str:
    source_name = language_display_name(source_language)
    target_name = language_display_name(target_language)
    return (
        f"You are a translator for {source_name} learners.\n"
        f"For each word or phrase below, provide its {target_name} translation. "
        "Use the meaning after the pipe as context so the translation matches the intended sense.\n"
        "Return ONLY a valid JSON array and nothing else - no markdown fences, no comments. "
        'Each element must be an object: {"word": "<the front text exactly as given>", '
        f'"translation": "<{target_name} translation>"}}.\n\n'
        "Words to translate:\n"
    )


def build_translation_prompt(
    words: list[tuple[str, str]],
    source_language: str = DEFAULT_LEARNING_LANGUAGE,
    target_language: str = DEFAULT_SUPPORT_LANGUAGE,
) -> str:
    lines = []
    for front, back in words:
        back_preview = (back or "").strip().replace("\n", " ")[:200]
        lines.append(f"- {front} | {back_preview}")
    return _prompt_header(source_language, target_language) + "\n".join(lines)
