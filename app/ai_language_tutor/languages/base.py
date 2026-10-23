from dataclasses import field, dataclass


@dataclass(frozen=True)
class LanguageSpec:
    code: str
    name_en: str
    name_native: str
    flag: str
    tts_tag: str
    translation_name: str
    stt_code: str | None = None
    word_separated: bool = True


@dataclass(frozen=True)
class StoryLevelSpec:
    cefr: str
    sentence_length: str
    grammar: tuple[str, ...]
    syntax: str
    vocabulary: str
    narrative: str


@dataclass(frozen=True)
class LanguagePack:
    spec: LanguageSpec
    tutor_overlay: str = ""
    grammar_notes: str = ""
    story_hints: str = ""
    story_levels: dict[int, StoryLevelSpec] = field(default_factory=dict)
    prompt_overrides: dict[str, str] = field(default_factory=dict)
    ui_strings: dict[str, str] = field(default_factory=dict)
    ui_plurals: dict[str, dict[str, str]] = field(default_factory=dict)

    @property
    def code(self) -> str:
        return self.spec.code
