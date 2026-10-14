from ai_language_tutor.services.stories.generation.generator import StoryRequest


SIZE_SPECS: dict[str, tuple[str, str]] = {
    "small": ("150-200 English words", "10-15 sentences"),
    "medium": ("350-400 English words", "25-30 sentences"),
    "large": ("700-800 English words", "45-55 sentences"),
}

LEVEL_SPECS: dict[int, str] = {
    1: "A1: very short simple sentences, present simple, basic everyday vocabulary",
    2: "A2: past tenses, simple compound sentences, familiar everyday topics",
    3: "B1: conditionals, reported speech, light idioms, a plot with a twist",
    4: "B2: complex sentences, phrasal verbs, irony and humour, subtle meaning",
    5: "C1: nested clauses, polysemous words, fine shades of meaning and nuance",
}

_HEADER = (
    "You are a creative English writer creating reading material for Russian-speaking learners.\n"
    "Write ONE complete, coherent and interesting story. Requirements:\n"
    "- It must be a self-contained story with a clear narrative arc: setup, conflict, resolution, "
    "and an explicit ending. Never end with 'to be continued' and never add meta-commentary.\n"
    "- Use a single main character and keep characters and tenses consistent.\n"
    "- The story must be original and feel natural, not like a grammar exercise.\n"
    "- Provide a faithful, sentence-by-sentence Russian translation of every sentence.\n"
)


def _level_line(level: int) -> str:
    return f"- Overall style must match level {level} ({LEVEL_SPECS.get(level, LEVEL_SPECS[3])}) for the whole text."


def _size_line(size: str) -> str:
    words, sentences = SIZE_SPECS.get(size, SIZE_SPECS["medium"])
    return f"- Target length: {words}, about {sentences}."


def _variety_lines(request: StoryRequest) -> list[str]:
    lines = []
    if request.genre:
        lines.append(f"- Genre: {request.genre}.")
    if request.setting:
        lines.append(f"- Setting: {request.setting}.")
    if request.tone:
        lines.append(f"- Tone: {request.tone}.")
    return lines


def _target_words_line(request: StoryRequest) -> str | None:
    if not request.target_words:
        return None
    words = ", ".join(request.target_words)
    return (
        "- Naturally weave in each of these words or phrases EXACTLY as written, using each one 2-3 times: "
        f"{words}. They may be above the requested level; keep the rest of the text at the requested level."
    )


def _avoid_line(request: StoryRequest) -> str | None:
    if not request.recent_titles:
        return None
    titles = "; ".join(request.recent_titles)
    return (
        "- Do NOT reuse the plots, characters or places of these existing stories; make this one clearly different: "
        f"{titles}."
    )


_FORMAT = (
    "- Title: 2-6 English words that reflect the story.\n"
    "Return ONLY a valid JSON object and nothing else - no markdown fences, no comments. Use this exact shape:\n"
    '{"title": "<short title>", "sentences": [{"en": "<English sentence>", "ru": "<Russian translation>"}]}\n'
    "Every sentence MUST have a non-empty 'en' and a non-empty 'ru'. Order the sentences as the story reads."
)


def build_story_prompt(request: StoryRequest) -> str:
    lines = [_HEADER, _level_line(request.level), _size_line(request.size)]
    lines.extend(_variety_lines(request))
    target = _target_words_line(request)
    if target:
        lines.append(target)
    avoid = _avoid_line(request)
    if avoid:
        lines.append(avoid)
    lines.append(_FORMAT)
    return "\n".join(lines) + "\n"
