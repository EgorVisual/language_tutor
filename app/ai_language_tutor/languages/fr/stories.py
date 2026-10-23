from ai_language_tutor.languages.base import StoryLevelSpec


STORY_HINTS = """STORY HINTS (French):
- Write natural, idiomatic French; prefer concrete actions and specific details over general statements.
- Respect French word order and agreement; keep the grammar and sentence length set by the level profile.
- Each JSON sentence must be self-contained so it can be translated on its own.
- Use natural French connectors and varied sentence rhythm; avoid textbook phrasing and clichés.
- End with a clear conclusion; never write "à suivre"."""


STORY_LEVELS: dict[int, StoryLevelSpec] = {
    1: StoryLevelSpec(
        cefr="A1",
        sentence_length="5-9 mots, 1 proposition",
        grammar=("présent", "passé composé (basic)", "articles", "et/mais/parce que"),
        syntax="phrases courtes à une proposition et ordre des mots simple",
        vocabulary="vocabulaire quotidien, noms concrets et verbes simples",
        narrative="une simple chaîne d'événements linéaire",
    ),
    2: StoryLevelSpec(
        cefr="A2",
        sentence_length="8-14 mots, 1-2 propositions",
        grammar=("passé composé", "imparfait", "futur proche", "pronoms relatifs qui/que", "connecteurs"),
        syntax="phrases composées simples et premières subordonnées",
        vocabulary="sujets familiers et expressions courantes",
        narrative="un personnage avec un objectif et un obstacle clair",
    ),
    3: StoryLevelSpec(
        cefr="B1",
        sentence_length="12-20 mots, 2-3 propositions",
        grammar=("plus-que-parfait", "conditionnel présent", "subjonctif présent", "discours indirect", "voix passive"),
        syntax="phrases complexes avec subordonnées et relatives",
        vocabulary="vocabulaire général élargi, idiomes légers et collocations",
        narrative="un choix avec des conséquences et un rebondissement",
    ),
    4: StoryLevelSpec(
        cefr="B2",
        sentence_length="16-26 mots, 3-4 propositions",
        grammar=(
            "conditionnel passé",
            "subjonctif passé",
            "gérondif",
            "participe présent",
            "pronoms relatifs complexes",
            "voix passive variée",
        ),
        syntax="phrases à plusieurs propositions avec ordre varié et subordonnées imbriquées",
        vocabulary="vocabulaire précis, idiomes et nuances de sens",
        narrative="sous-texte, ironie et motivation ambiguë",
    ),
    5: StoryLevelSpec(
        cefr="C1",
        sentence_length="20-35 mots, subordonnées fortement imbriquées",
        grammar=(
            "subjonctif imparfait/passé",
            "inversion",
            "mise en relief",
            "nominalisation",
            "concordance des temps",
            "style soutenu",
        ),
        syntax="phrases denses à imbrication profonde et rythme varié",
        vocabulary="vocabulaire riche et nuancé, mots polysémiques",
        narrative="litote, ambiguïté morale et nuances subtiles",
    ),
}
