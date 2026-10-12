_PROMPT_HEADER = (
    "You are a translator for Russian-speaking English learners.\n"
    "For each word or phrase below, provide its Russian translation. "
    "Use the meaning after the pipe as context so the translation matches the intended sense.\n"
    "Return ONLY a valid JSON array and nothing else - no markdown fences, no comments. "
    'Each element must be an object: {"word": "<the front text exactly as given>", '
    '"translation": "<Russian translation>"}.\n\n'
    "Words to translate:\n"
)


def build_translation_prompt(words: list[tuple[str, str]]) -> str:
    lines = []
    for front, back in words:
        back_preview = (back or "").strip().replace("\n", " ")[:200]
        lines.append(f"- {front} | {back_preview}")
    return _PROMPT_HEADER + "\n".join(lines)
