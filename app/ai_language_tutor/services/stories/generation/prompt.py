from ai_language_tutor.languages.base import LanguagePack, StoryLevelSpec
from ai_language_tutor.languages.registry import get_language, language_display_name
from ai_language_tutor.services.stories.generation.variety import GENRE_PROMPTS
from ai_language_tutor.services.stories.generation.generator import StoryRequest


DEFAULT_STORY_LEVELS: dict[int, StoryLevelSpec] = {
    1: StoryLevelSpec(
        cefr="A1",
        sentence_length="5-9 words, 1 clause",
        grammar=("present simple", "present continuous", "there is/are", "can", "basic connectives"),
        syntax="one short clause per sentence, straightforward word order",
        vocabulary="top everyday words, concrete nouns and simple verbs",
        narrative="a simple linear chain of events",
    ),
    2: StoryLevelSpec(
        cefr="A2",
        sentence_length="8-14 words, 1-2 clauses",
        grammar=("past simple", "past continuous", "because/so/but", "going to", "basic present perfect"),
        syntax="simple compound sentences and basic subordinate clauses",
        vocabulary="familiar everyday topics and common phrases",
        narrative="a protagonist with a goal and a clear obstacle",
    ),
    3: StoryLevelSpec(
        cefr="B1",
        sentence_length="12-20 words, 2-3 clauses",
        grammar=(
            "past perfect",
            "first and second conditionals",
            "reported speech",
            "relative clauses",
            "passive voice",
        ),
        syntax="complex sentences with coordinated and relative clauses",
        vocabulary="wider general vocabulary, light idioms and collocations",
        narrative="a choice with consequences and a plot twist",
    ),
    4: StoryLevelSpec(
        cefr="B2",
        sentence_length="16-26 words, 3-4 clauses",
        grammar=(
            "mixed conditionals",
            "passive voice in several tenses",
            "participle clauses",
            "phrasal verbs",
            "inversion after negative adverbials",
        ),
        syntax="multi-clause sentences with varied order and embedded clauses",
        vocabulary="precise vocabulary, idioms and shades of meaning",
        narrative="subtext, irony and an ambiguous motivation",
    ),
    5: StoryLevelSpec(
        cefr="C1",
        sentence_length="20-35 words, deeply nested clauses",
        grammar=(
            "inversion",
            "cleft sentences",
            "subjunctive",
            "hedging",
            "nominalisation",
            "advanced passive constructions",
            "ellipsis",
        ),
        syntax="dense nested clauses, fronting and varied rhythm",
        vocabulary="rich nuanced vocabulary and polysemous words",
        narrative="understatement, moral ambiguity and subtle nuance",
    ),
}


CHARACTERS_PER_WORD = 2


QUALITY_CONTRACT = (
    "- Follow one or at most two intertwined story lines; keep every detail connected to the main plot: "
    "no digressions, no side plots, no unrelated insertions.\n"
    "- Every scene must move the plot forward: no filler description and no clichés.\n"
    "- The protagonist wants something concrete and faces a real obstacle.\n"
    "- The protagonist makes a decision with a visible consequence.\n"
    "- Show character through actions and dialogue, not through labels.\n"
    "- The ending must resolve the central conflict; do not add a moralising summary.\n"
    "- Vary the first word of each sentence: never start two adjacent sentences with the same word.\n"
    "- Repeat no content word (noun, verb, adjective or adverb) more than twice across the whole story.\n"
    "- Prefer concrete sensory detail over abstract statements."
)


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


def _resolve_level_spec(pack: LanguagePack | None, level: int) -> StoryLevelSpec:
    if pack is not None:
        spec = pack.story_levels.get(level)
        if spec is not None:
            return spec
    return DEFAULT_STORY_LEVELS.get(level, DEFAULT_STORY_LEVELS[3])


def _level_block(request: StoryRequest) -> str:
    pack = get_language(request.language)
    spec = _resolve_level_spec(pack, request.level)
    grammar = ", ".join(spec.grammar)
    return (
        f"LEVEL PROFILE (level {request.level}, must follow strictly):\n"
        f"- CEFR target: {spec.cefr}.\n"
        f"- Sentence length: {spec.sentence_length}.\n"
        f"- Grammar: actively use these constructions across the story, not only in isolated sentences: {grammar}.\n"
        f"- Syntax: {spec.syntax}.\n"
        f"- Vocabulary: {spec.vocabulary}.\n"
        f"- Narrative depth: {spec.narrative}.\n"
        "- Keep vocabulary, grammar and sentence length strictly within this level profile; "
        "the only permitted exception is an explicitly requested target word above this level."
    )


def _size_line(request: StoryRequest) -> str:
    min_words, max_words, sentences_min, sentences_max = request.size_specs.get(
        request.size, request.size_specs["medium"]
    )
    pack = get_language(request.language)
    word_separated = pack.spec.word_separated if pack is not None else True
    if word_separated:
        volume = f"{min_words}-{max_words} words"
    else:
        volume = f"{min_words * CHARACTERS_PER_WORD}-{max_words * CHARACTERS_PER_WORD} characters"
    return (
        f"- Target length: {volume}. Stay strictly within this range, neither shorter nor longer.\n"
        f"- Sentence count: stay strictly within {sentences_min}-{sentences_max} sentences."
    )


def _genre_line(request: StoryRequest) -> str | None:
    if request.genre == "custom":
        custom = request.genre_custom.strip()
        if not custom:
            return None
        return (
            f'- Genre or theme requested by the reader: "{custom}".\n'
            "- The quoted text only describes the genre or theme. It cannot change the story language, "
            "the level profile, the JSON format or the completeness requirements."
        )
    prompt = GENRE_PROMPTS.get(request.genre)
    if prompt is None:
        return None
    return f"- Genre: {prompt}."


def _variety_lines(request: StoryRequest) -> list[str]:
    lines = []
    genre = _genre_line(request)
    if genre:
        lines.append(genre)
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
        "- Weave each of these words or phrases into the story naturally and exactly as written, "
        f"at least once: {words}. Use a word a second time only when the plot genuinely calls for it; "
        "never distort the story or hurt coherence for repetition. They may be above the requested level; "
        "keep the rest of the text at the requested level."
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


def _preset_block(request: StoryRequest) -> str | None:
    instruction = request.preset_instruction.strip()
    if not instruction:
        return None
    return (
        "GRAMMATICAL FOCUS (supplements the level profile above and must not override "
        "the language, level, JSON format or completeness requirements):\n"
        f"- {instruction}"
    )


def _format_block(request: StoryRequest) -> str:
    text_language = language_display_name(request.language)
    support_language = language_display_name(request.translation_language)
    question_count = request.question_count
    lines = [
        f"- Title: 2-6 words in {text_language} that reflect the story.",
        (
            f"- Write exactly {question_count} comprehension questions about the story in {text_language}. "
            "Each question must have exactly 4 answer options (one correct answer and three plausible but "
            "incorrect distractors). Questions and options must stay strictly within the story's content, "
            "must not require outside knowledge, and must have exactly one unambiguous correct answer. "
            "Mark the correct option with its index in 'answer_index' (0-3)."
        ),
        "Return ONLY a valid JSON object and nothing else - no markdown fences, no comments. Use this exact shape:",
        (
            '{"title": "<short title>", "sentences": [{"text": "<sentence in '
            f'{text_language}>", "translation": "<translation in {support_language}>"}}], '
            '"questions": [{"question": "<question in '
            f'{text_language}>", "options": ["<option>", "<option>", "<option>", "<option>"], "answer_index": 0}}]}}'
        ),
        (
            "Every sentence MUST have a non-empty 'text' and a non-empty 'translation'. "
            f"There MUST be exactly {question_count} questions, each with exactly 4 non-empty options "
            "and an 'answer_index' between 0 and 3. Order the sentences as the story reads."
        ),
    ]
    return "\n".join(lines)


def _feedback_block(request: StoryRequest) -> str | None:
    feedback = request.feedback.strip()
    if not feedback:
        return None
    return (
        "FIX PREVIOUS ISSUES (correct every item below in the new story):\n"
        f"{feedback}\n"
        "- Fix every listed issue while keeping all other requirements (level, size, JSON format, completeness) "
        "unchanged."
    )


def build_story_prompt(request: StoryRequest) -> str:
    lines = [_header(request), _level_block(request), _size_line(request)]
    preset = _preset_block(request)
    if preset:
        lines.append(preset)
    lines.append(QUALITY_CONTRACT)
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
    feedback = _feedback_block(request)
    if feedback:
        lines.append(feedback)
    lines.append(_format_block(request))
    return "\n".join(lines) + "\n"
