import json
from typing import Any
from pathlib import Path
import pkgutil
import importlib

from core.log_config import logger
from ai_language_tutor.languages.base import LanguagePack, LanguageSpec, StoryLevelSpec


LANGUAGES_DIR = Path(__file__).parent
PACKAGE_NAME = "ai_language_tutor.languages"

DEFAULT_LEARNING_LANGUAGE = "en"
DEFAULT_SUPPORT_LANGUAGE = "ru"

_REQUIRED_PACKAGE_PARTS = ("spec", "tutor", "grammar", "stories")

_registry: dict[str, LanguagePack] | None = None


class LanguagePackError(Exception):
    pass


def _load_ui(pack_dir: Path) -> tuple[dict[str, str], dict[str, dict[str, str]]]:
    ui_path = pack_dir / "ui.json"
    try:
        payload = json.loads(ui_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise LanguagePackError(f"invalid ui.json in {pack_dir.name}: {exc}") from exc

    if not isinstance(payload, dict):
        raise LanguagePackError(f"ui.json in {pack_dir.name} must be an object")

    strings = payload.get("strings", {})
    plurals = payload.get("plurals", {})
    if not isinstance(strings, dict) or not all(isinstance(v, str) for v in strings.values()):
        raise LanguagePackError(f"ui.json in {pack_dir.name} has invalid 'strings'")
    if not isinstance(plurals, dict) or not all(isinstance(v, dict) for v in plurals.values()):
        raise LanguagePackError(f"ui.json in {pack_dir.name} has invalid 'plurals'")
    return strings, plurals


def _load_story_levels(code: str, raw: object) -> dict[int, StoryLevelSpec]:
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise LanguagePackError(f"STORY_LEVELS in '{code}' must be a dict")
    levels: dict[int, StoryLevelSpec] = {}
    for key, value in raw.items():
        try:
            level = int(key)
        except (TypeError, ValueError) as exc:
            raise LanguagePackError(f"STORY_LEVELS in '{code}' has non-integer key '{key}'") from exc
        if not 1 <= level <= 5:
            raise LanguagePackError(f"STORY_LEVELS in '{code}' has unsupported level '{level}'")
        if not isinstance(value, StoryLevelSpec):
            raise LanguagePackError(f"STORY_LEVELS in '{code}' level '{level}' must be StoryLevelSpec")
        levels[level] = value
    return levels


def _load_pack(code: str) -> LanguagePack:
    module_name = f"{PACKAGE_NAME}.{code}"
    try:
        module = importlib.import_module(module_name)
    except ImportError as exc:
        raise LanguagePackError(f"cannot import language pack '{code}': {exc}") from exc

    pack_dir = LANGUAGES_DIR / code
    for part in _REQUIRED_PACKAGE_PARTS:
        if not (pack_dir / f"{part}.py").is_file():
            raise LanguagePackError(f"language pack '{code}' is missing '{part}.py'")

    spec = getattr(module, "SPEC", None)
    if not isinstance(spec, LanguageSpec):
        raise LanguagePackError(f"language pack '{code}' must define SPEC of type LanguageSpec")
    if spec.code != code:
        raise LanguagePackError(f"language pack '{code}' declares mismatched code '{spec.code}'")

    tutor_module = importlib.import_module(f"{module_name}.tutor")
    grammar_module = importlib.import_module(f"{module_name}.grammar")
    stories_module = importlib.import_module(f"{module_name}.stories")

    strings, plurals = _load_ui(pack_dir)
    overrides = getattr(tutor_module, "PROMPT_OVERRIDES", {}) or {}
    if not isinstance(overrides, dict):
        raise LanguagePackError(f"PROMPT_OVERRIDES in '{code}' must be a dict")

    return LanguagePack(
        spec=spec,
        tutor_overlay=str(getattr(tutor_module, "TUTOR_OVERLAY", "")),
        grammar_notes=str(getattr(grammar_module, "GRAMMAR_NOTES", "")),
        story_hints=str(getattr(stories_module, "STORY_HINTS", "")),
        story_levels=_load_story_levels(code, getattr(stories_module, "STORY_LEVELS", None)),
        prompt_overrides={str(k): str(v) for k, v in overrides.items()},
        ui_strings=strings,
        ui_plurals=plurals,
    )


def _discover_codes() -> list[str]:
    codes: list[str] = []
    for module in pkgutil.iter_modules([str(LANGUAGES_DIR)]):
        if not module.ispkg:
            continue
        if (LANGUAGES_DIR / module.name / "__init__.py").is_file():
            codes.append(module.name)
    return sorted(codes)


def _build_registry() -> dict[str, LanguagePack]:
    packs: dict[str, LanguagePack] = {}
    for code in _discover_codes():
        try:
            packs[code] = _load_pack(code)
        except LanguagePackError as exc:  # noqa: PERF203
            logger.warning("Skipping invalid language pack: %s", exc)
    return packs


def get_registry() -> dict[str, LanguagePack]:
    global _registry
    if _registry is None:
        _registry = _build_registry()
    return _registry


def get_language(code: str) -> LanguagePack | None:
    return get_registry().get(code)


def list_languages() -> list[LanguagePack]:
    return list(get_registry().values())


def is_registered(code: str) -> bool:
    return code in get_registry()


def language_display_name(code: str) -> str:
    """Возвращает английское название языка для использования в промптах."""
    pack = get_language(code)
    if pack is None:
        return code
    return str(pack.spec.translation_name)


def get_default_learning_language() -> str:
    return DEFAULT_LEARNING_LANGUAGE


def get_default_support_language() -> str:
    return DEFAULT_SUPPORT_LANGUAGE


def validate_ui_parity(reference_code: str = DEFAULT_LEARNING_LANGUAGE) -> list[str]:
    """Возвращает список расхождений наборов ключей UI относительно эталонного языка."""
    registry = get_registry()
    reference = registry.get(reference_code)
    if reference is None:
        return [f"reference language '{reference_code}' is not registered"]

    reference_keys = set(reference.ui_strings)
    issues: list[str] = []
    for code, pack in sorted(registry.items()):
        missing = sorted(reference_keys - set(pack.ui_strings))
        extra = sorted(set(pack.ui_strings) - reference_keys)
        for key in missing:
            issues.append(f"{code}: missing key '{key}'")
        for key in extra:
            issues.append(f"{code}: unknown key '{key}'")
    return issues


def language_public_dict(pack: LanguagePack) -> dict[str, Any]:
    spec = pack.spec
    return {
        "code": spec.code,
        "name_en": spec.name_en,
        "name_native": spec.name_native,
        "flag": spec.flag,
        "tts_tag": spec.tts_tag,
        "stt_code": spec.stt_code,
    }
