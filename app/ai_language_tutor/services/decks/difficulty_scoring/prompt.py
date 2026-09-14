DIFFICULTY_SCORE_MIN = 1
DIFFICULTY_SCORE_MAX = 10

_PROMPT_HEADER = (
    "You are a vocabulary advisor for Russian-speaking English learners.\n"
    "For each word or phrase below, rate on a scale from 1 to 10 how difficult it is "
    "for a Russian-speaking learner to learn: 1 means trivial (known even to beginners), "
    "10 means very hard (rare, advanced vocabulary).\n"
    "Return ONLY a valid JSON array and nothing else - no markdown fences, no comments. "
    'Each element must be an object: {"word": "<the front text exactly as given>", '
    '"score": <integer between 1 and 10>}.\n\n'
    "Words to rate:\n"
)


def build_difficulty_prompt(words: list[tuple[str, str]]) -> str:
    lines = []
    for front, back in words:
        back_preview = (back or "").strip().replace("\n", " ")[:200]
        lines.append(f"- {front} | {back_preview}")
    return _PROMPT_HEADER + "\n".join(lines)