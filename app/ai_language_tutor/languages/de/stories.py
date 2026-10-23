from ai_language_tutor.languages.base import StoryLevelSpec


STORY_HINTS = """STORY HINTS (German):
- Write natural, idiomatic German; prefer concrete actions and specific details over general statements.
- Respect German word order and case government; keep the grammar and sentence length set by the level profile.
- Each JSON sentence must be self-contained so it can be translated on its own.
- Use natural German connectors and varied sentence rhythm; avoid textbook phrasing and clichés.
- End with a clear conclusion; never write "Fortsetzung folgt"."""


STORY_LEVELS: dict[int, StoryLevelSpec] = {
    1: StoryLevelSpec(
        cefr="A1",
        sentence_length="5-9 Wörter, 1 Hauptsatz",
        grammar=("Präsens", "Perfekt (basic)", "Modalverben", "und/aber/weil"),
        syntax="einfache Hauptsätze mit klarer Verbzweitstellung",
        vocabulary="Alltagswortschatz, konkrete Nomen und einfache Verben",
        narrative="eine einfache lineare Ereigniskette",
    ),
    2: StoryLevelSpec(
        cefr="A2",
        sentence_length="8-14 Wörter, 1-2 Teilsätze",
        grammar=(
            "Präteritum",
            "Perfekt",
            "Nebensätze mit weil/dass/wenn",
            "trennbare Verben",
            "Modalverben in der Vergangenheit",
        ),
        syntax="einfache Satzgefüge und erste Nebensätze",
        vocabulary="vertraute Alltagsthemen und häufige Wendungen",
        narrative="eine Hauptfigur mit Ziel und klarem Hindernis",
    ),
    3: StoryLevelSpec(
        cefr="B1",
        sentence_length="12-20 Wörter, 2-3 Teilsätze",
        grammar=("Passiv Präsens/Präteritum", "Konjunktiv II", "Plusquamperfekt", "Relativsätze", "indirekte Rede"),
        syntax="komplexere Satzgefüge mit Relativ- und Nebensätzen",
        vocabulary="breiterer Wortschatz, leichte Idiome und Kollokationen",
        narrative="eine Entscheidung mit Folgen und eine Wendung",
    ),
    4: StoryLevelSpec(
        cefr="B2",
        sentence_length="16-26 Wörter, 3-4 Teilsätze",
        grammar=(
            "Passiv in mehreren Zeitformen",
            "Konjunktiv II der Vergangenheit",
            "Konjunktiv I",
            "Partizipialkonstruktionen",
            "Nominalisierung",
        ),
        syntax="mehrgliedrige Satzgefüge mit eingebetteten Nebensätzen",
        vocabulary="präziser Wortschatz, Idiome und Bedeutungsnuancen",
        narrative="Subtext, Ironie und ambivalente Motivation",
    ),
    5: StoryLevelSpec(
        cefr="C1",
        sentence_length="20-35 Wörter, tief verschachtelte Nebensätze",
        grammar=(
            "erweiterte Partizipialattribute",
            "Nominalstil",
            "Funktionsverbgefüge",
            "Konjunktiv I/II",
            "komplexe Satzgefüge",
            "Inversion",
        ),
        syntax="dichte verschachtelte Satzgefüge mit variierter Stellung",
        vocabulary="nuancierter, gehobener Wortschatz und mehrdeutige Wörter",
        narrative="Untertreibung, moralische Ambivalenz und feine Nuancen",
    ),
}
