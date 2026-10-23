from ai_language_tutor.languages.base import StoryLevelSpec


STORY_HINTS = """STORY HINTS (Italian):
- Write natural, idiomatic Italian; prefer concrete actions and specific details over general statements.
- Respect Italian word order and agreement; keep the grammar and sentence length set by the level profile.
- Each JSON sentence must be self-contained so it can be translated on its own.
- Use natural Italian connectors and varied sentence rhythm; avoid textbook phrasing and clichés.
- End with a clear conclusion; never write "continua"."""


STORY_LEVELS: dict[int, StoryLevelSpec] = {
    1: StoryLevelSpec(
        cefr="A1",
        sentence_length="5-9 parole, 1 proposizione",
        grammar=("presente", "passato prossimo (basic)", "verbi modali", "connettivi semplici"),
        syntax="frasi brevi a una proposizione con ordine delle parole semplice",
        vocabulary="lessico quotidiano, nomi concreti e verbi semplici",
        narrative="una semplice catena di eventi lineare",
    ),
    2: StoryLevelSpec(
        cefr="A2",
        sentence_length="8-14 parole, 1-2 proposizioni",
        grammar=("passato prossimo", "imperfetto", "futuro semplice", "pronomi relativi", "connettivi"),
        syntax="frasi composte semplici e prime subordinate",
        vocabulary="argomenti familiari ed espressioni comuni",
        narrative="un protagonista con un obiettivo e un ostacolo chiaro",
    ),
    3: StoryLevelSpec(
        cefr="B1",
        sentence_length="12-20 parole, 2-3 proposizioni",
        grammar=("trapassato prossimo", "congiuntivo presente", "condizionale", "discorso indiretto", "passivo"),
        syntax="frasi complesse con coordinate, subordinate e relative",
        vocabulary="lessico generale più ampio, modi di dire leggeri e collocazioni",
        narrative="una scelta con conseguenze e un colpo di scena",
    ),
    4: StoryLevelSpec(
        cefr="B2",
        sentence_length="16-26 parole, 3-4 proposizioni",
        grammar=(
            "congiuntivo imperfetto",
            "periodo ipotetico",
            "condizionale passato",
            "passivo",
            "pronomi combinati",
            "relative complesse",
        ),
        syntax="frasi a più proposizioni con ordine vario e subordinate incassate",
        vocabulary="lessico preciso, modi di dire e sfumature di significato",
        narrative="sottotesto, ironia e motivazione ambigua",
    ),
    5: StoryLevelSpec(
        cefr="C1",
        sentence_length="20-35 parole, proposizioni profondamente annidate",
        grammar=(
            "congiuntivo trapassato",
            "periodo ipotetico misto",
            "impersonale",
            "nominalizzazione",
            "inversioni",
            "discorso indiretto avanzato",
        ),
        syntax="frasi dense con annidamento profondo e ritmo variato",
        vocabulary="lessico ricco e sfumato, parole polisemiche",
        narrative="sottrazione, ambiguità morale e sfumature sottili",
    ),
}
