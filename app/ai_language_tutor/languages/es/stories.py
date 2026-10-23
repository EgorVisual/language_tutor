from ai_language_tutor.languages.base import StoryLevelSpec


STORY_HINTS = """STORY HINTS (Spanish):
- Write natural, idiomatic Spanish; prefer concrete actions and specific details over general statements.
- Respect Spanish word order and agreement; keep the grammar and sentence length set by the level profile.
- Each JSON sentence must be self-contained so it can be translated on its own.
- Use natural Spanish connectors and varied sentence rhythm; avoid textbook phrasing and clichés.
- End with a clear conclusion; never write "continuará"."""


STORY_LEVELS: dict[int, StoryLevelSpec] = {
    1: StoryLevelSpec(
        cefr="A1",
        sentence_length="5-9 palabras, 1 cláusula",
        grammar=("presente", "ir a + infinitivo", "hay", "gustar", "conectores básicos"),
        syntax="frases cortas de una cláusula con orden de palabras sencillo",
        vocabulary="vocabulario cotidiano, sustantivos concretos y verbos simples",
        narrative="una cadena de acontecimientos lineal y sencilla",
    ),
    2: StoryLevelSpec(
        cefr="A2",
        sentence_length="8-14 palabras, 1-2 cláusulas",
        grammar=("pretérito indefinido", "imperfecto", "futuro próximo", "porque/pero", "pronombres relativos"),
        syntax="frases compuestas sencillas y primeras subordinadas",
        vocabulary="temas familiares y expresiones frecuentes",
        narrative="un protagonista con un objetivo y un obstáculo claro",
    ),
    3: StoryLevelSpec(
        cefr="B1",
        sentence_length="12-20 palabras, 2-3 cláusulas",
        grammar=(
            "pretérito perfecto",
            "pluscuamperfecto",
            "subjuntivo presente",
            "condicional",
            "estilo indirecto",
            "pasiva",
        ),
        syntax="oraciones complejas con coordinadas, subordinadas y relativas",
        vocabulary="vocabulario general amplio, modismos ligeros y colocaciones",
        narrative="una decisión con consecuencias y un giro argumental",
    ),
    4: StoryLevelSpec(
        cefr="B2",
        sentence_length="16-26 palabras, 3-4 cláusulas",
        grammar=(
            "condicional compuesto",
            "subjuntivo imperfecto",
            "pasiva refleja",
            "perífrasis verbales",
            "oraciones relativas complejas",
        ),
        syntax="oraciones de varias cláusulas con orden variado y subordinadas incrustadas",
        vocabulary="léxico preciso, modismos y matices de significado",
        narrative="subtexto, ironía y motivación ambigua",
    ),
    5: StoryLevelSpec(
        cefr="C1",
        sentence_length="20-35 palabras, cláusulas profundamente anidadas",
        grammar=(
            "subjuntivo avanzado",
            "pluscuamperfecto de subjuntivo",
            "inversión",
            "nominalización",
            "marcadores discursivos",
            "estilo indirecto libre",
        ),
        syntax="oraciones densas con anidamiento profundo y ritmo variado",
        vocabulary="léxico rico y matizado, palabras polisémicas",
        narrative="atenuación, ambigüedad moral y matices sutiles",
    ),
}
