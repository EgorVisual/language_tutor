from ai_language_tutor.languages.base import StoryLevelSpec


STORY_HINTS = """STORY HINTS (Japanese):
- Write natural, idiomatic Japanese; prefer concrete actions and specific details over general statements.
- Keep the register consistent throughout the story and follow the grammar and length set by the level profile.
- Japanese text has no spaces; each JSON sentence must be self-contained so it can be translated on its own.
- Use natural Japanese connectors and varied sentence rhythm; avoid textbook phrasing and clichés.
- End with a clear conclusion; never write 「つづく」."""


STORY_LEVELS: dict[int, StoryLevelSpec] = {
    1: StoryLevelSpec(
        cefr="A1",
        sentence_length="10-20 characters, 1 clause",
        grammar=("です/ます", "present and past tense", "basic particles は/が/を/に", "て-form (basic)"),
        syntax="short single-clause sentences with clear particle structure",
        vocabulary="basic everyday words written with common kana and kanji",
        narrative="a simple linear chain of events",
    ),
    2: StoryLevelSpec(
        cefr="A2",
        sentence_length="20-35 characters, 1-2 clauses",
        grammar=(
            "plain and polite forms",
            "て/た forms",
            "ない form",
            "と/たら conditionals",
            "basic relative clauses",
        ),
        syntax="simple compound sentences and first subordinate clauses",
        vocabulary="familiar everyday topics and common expressions",
        narrative="a protagonist with a goal and a clear obstacle",
    ),
    3: StoryLevelSpec(
        cefr="B1",
        sentence_length="35-55 characters, 2-3 clauses",
        grammar=(
            "ば/たら/と conditionals",
            "受身 (passive)",
            "使役 (causative, basic)",
            "ている/てある",
            "keigo basics",
        ),
        syntax="complex sentences with relative and subordinate clauses",
        vocabulary="wider general vocabulary, light idioms and collocations",
        narrative="a choice with consequences and a plot twist",
    ),
    4: StoryLevelSpec(
        cefr="B2",
        sentence_length="55-80 characters, 3-4 clauses",
        grammar=(
            "使役受身",
            "尊敬語/謙譲語",
            "複文 with ので/のに/ながら",
            "advanced conditionals",
            "nominalisation こと/の",
        ),
        syntax="multi-clause sentences with embedded clauses and varied order",
        vocabulary="precise vocabulary, idioms and shades of meaning",
        narrative="subtext, irony and an ambiguous motivation",
    ),
    5: StoryLevelSpec(
        cefr="C1",
        sentence_length="80-120 characters, deeply nested clauses",
        grammar=(
            "文語的表現",
            "省略 (ellipsis)",
            "倒置 (inversion)",
            "advanced keigo",
            "complex subordination",
            "topic fronting は/も",
        ),
        syntax="dense nested clauses with ellipsis and varied rhythm",
        vocabulary="rich nuanced vocabulary and polysemous words",
        narrative="understatement, moral ambiguity and subtle nuance",
    ),
}
