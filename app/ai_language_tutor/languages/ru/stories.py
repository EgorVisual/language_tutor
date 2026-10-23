from ai_language_tutor.languages.base import StoryLevelSpec


STORY_HINTS = """STORY HINTS (Russian):
- Write natural, idiomatic Russian; prefer concrete actions and specific details over general statements.
- Respect Russian aspect, case government and word order; keep the grammar and sentence length set by the level profile.
- Each JSON sentence must be self-contained so it can be translated on its own.
- Use natural Russian connectors and varied sentence rhythm; avoid textbook phrasing and clichés.
- End with a clear conclusion; never write "продолжение следует"."""


STORY_LEVELS: dict[int, StoryLevelSpec] = {
    1: StoryLevelSpec(
        cefr="A1",
        sentence_length="5-9 слов, 1 клауза",
        grammar=("настоящее время", "прошедшее время", "базовые союзы и/или/но", "простые глаголы движения"),
        syntax="короткие простые предложения с прямым порядком слов",
        vocabulary="бытовая лексика, конкретные существительные и простые глаголы",
        narrative="простая линейная цепочка событий",
    ),
    2: StoryLevelSpec(
        cefr="A2",
        sentence_length="8-14 слов, 1-2 клаузы",
        grammar=(
            "виды глагола (basic)",
            "будущее время",
            "падежи",
            "сложносочинённые предложения",
            "союзы потому что/когда/если",
        ),
        syntax="простые сложные предложения и первые придаточные",
        vocabulary="знакомые бытовые темы и частотные выражения",
        narrative="герой с целью и ясным препятствием",
    ),
    3: StoryLevelSpec(
        cefr="B1",
        sentence_length="12-20 слов, 2-3 клаузы",
        grammar=(
            "видовые пары",
            "причастия и деепричастия (basic)",
            "условное наклонение",
            "сложноподчинённые с который/хотя/если",
            "страдательный залог (basic)",
        ),
        syntax="сложноподчинённые предложения с относительными и условными придаточными",
        vocabulary="более широкий словарь, лёгкие идиомы и коллокации",
        narrative="выбор с последствиями и поворот сюжета",
    ),
    4: StoryLevelSpec(
        cefr="B2",
        sentence_length="16-26 слов, 3-4 клаузы",
        grammar=(
            "причастия и деепричастия",
            "страдательный залог",
            "инверсия",
            "сложные союзы",
            "вводные конструкции",
        ),
        syntax="многочастные предложения с вложенными придаточными и вариативным порядком",
        vocabulary="точная лексика, идиомы и смысловые оттенки",
        narrative="подтекст, ирония и неоднозначная мотивация",
    ),
    5: StoryLevelSpec(
        cefr="C1",
        sentence_length="20-35 слов, глубоко вложенные клаузы",
        grammar=(
            "парцелляция",
            "номинализация",
            "авторская пунктуация",
            "сложные бессоюзные предложения",
            "инверсия",
            "стилистические нюансы",
        ),
        syntax="плотные многоуровневые конструкции с вариативным ритмом",
        vocabulary="богатая нюансированная лексика и многозначные слова",
        narrative="недосказанность, моральная неоднозначность и тонкие нюансы",
    ),
}
