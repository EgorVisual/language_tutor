from ai_language_tutor.languages.base import StoryLevelSpec


STORY_HINTS = """STORY HINTS (English):
- Write natural, idiomatic English; prefer concrete actions and specific details over general statements.
- Keep the grammar and sentence length set by the level profile; do not simplify below it.
- Each JSON sentence must be self-contained so it can be translated on its own.
- Use natural English connectors and varied sentence rhythm; avoid textbook phrasing and clichés.
- End with a clear conclusion; never write "to be continued"."""


STORY_LEVELS: dict[int, StoryLevelSpec] = {
    1: StoryLevelSpec(
        cefr="A1",
        sentence_length="5-9 words, 1 clause",
        grammar=("present simple", "present continuous", "there is/are", "can", "basic connectives"),
        syntax="one short clause per sentence with straightforward word order",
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
