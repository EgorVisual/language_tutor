from ai_language_tutor.languages.registry import get_language, language_display_name
from ai_language_tutor.services.stories.generation.generator import StoryRequest


SIZE_SPECS: dict[str, tuple[int, int, int, int]] = {
    "small": (150, 200, 10, 15),
    "medium": (350, 400, 25, 30),
    "large": (700, 800, 45, 55),
}

CHARACTERS_PER_WORD = 2

LEVEL_SPECS: dict[int, str] = {
    1: "A1: very short simple sentences, present simple, basic everyday vocabulary",
    2: "A2: past tenses, simple compound sentences, familiar everyday topics",
    3: "B1: conditionals, reported speech, light idioms, a plot with a twist",
    4: "B2: complex sentences, phrasal verbs, irony and humour, subtle meaning",
    5: "C1: nested clauses, polysemous words, fine shades of meaning and nuance",
}


def _header(request: StoryRequest) -> str:
    text_language = language_display_name(request.language)
    support_language = language_display_name(request.translation_language)
    return (
        "You are a creative writer creating reading material for language learners.\n"
        f"Write ONE complete, coherent and interesting story in {text_language}. Requirements:\n"
        "- It must be a self-contained story with a clear narrative arc: setup, conflict, resolution, "
        "and an explicit ending. Never end with 'to be continued' and never add meta-commentary.\n"
        "- Use a single main character and keep characters and tenses consistent.\n"
        "- The story must be original and feel natural, not like a grammar exercise.\n"
        f"- Provide a faithful, sentence-by-sentence {support_language} translation of every sentence.\n"
    )


def _level_line(level: int) -> str:
    return f"- Overall style must match level {level} ({LEVEL_SPECS.get(level, LEVEL_SPECS[3])}) for the whole text."


def _size_line(request: StoryRequest) -> str:
    min_words, max_words, sentences_min, sentences_max = SIZE_SPECS.get(request.size, SIZE_SPECS["medium"])
    pack = get_language(request.language)
    word_separated = pack.spec.word_separated if pack is not None else True
    if word_separated:
        volume = f"{min_words}-{max_words} words"
    else:
        volume = f"{min_words * CHARACTERS_PER_WORD}-{max_words * CHARACTERS_PER_WORD} characters"
    return f"- Target length: {volume}, about {sentences_min}-{sentences_max} sentences."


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


def _hints_block(request: StoryRequest) -> str | None:
    pack = get_language(request.language)
    if pack is None:
        return None
    hints: str = pack.story_hints
    return hints or None


def _format_block(request: StoryRequest) -> str:
    text_language = language_display_name(request.language)
    support_language = language_display_name(request.translation_language)
    return (
        f"- Title: 2-6 words in {text_language} that reflect the story.\n"
        "Return ONLY a valid JSON object and nothing else - no markdown fences, no comments. Use this exact shape:\n"
        '{"title": "<short title>", "sentences": [{"text": "<sentence in '
        f'{text_language}>", "translation": "<translation in {support_language}>"}}]}}\n'
        "Every sentence MUST have a non-empty 'text' and a non-empty 'translation'. "
        "Order the sentences as the story reads."
    )


def build_story_prompt(request: StoryRequest) -> str:
    lines = [_header(request), _level_line(request.level), _size_line(request)]
    lines.extend(_variety_lines(request))
    target = _target_words_line(request)
    if target:
        lines.append(target)
    avoid = _avoid_line(request)
    if avoid:
        lines.append(avoid)
    hints = _hints_block(request)
    if hints:
        lines.append(hints)
    lines.append(_format_block(request))
    return "\n".join(lines) + "\n"
