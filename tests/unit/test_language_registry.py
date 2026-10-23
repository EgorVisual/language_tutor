import json
from pathlib import Path

import pytest
from ai_language_tutor.languages import registry
from ai_language_tutor.languages.registry import (
    LanguagePackError,
    _load_ui,
    get_language,
    get_registry,
    is_registered,
    list_languages,
    _discover_codes,
    validate_ui_parity,
    language_display_name,
)


EXPECTED_LANGUAGES = ["de", "en", "es", "fr", "it", "ja", "ru"]


def test_registry_discovers_all_language_packages() -> None:
    assert _discover_codes() == EXPECTED_LANGUAGES
    assert sorted(get_registry()) == EXPECTED_LANGUAGES


def test_every_pack_is_loaded_with_matching_spec() -> None:
    for pack in list_languages():
        assert pack.spec.code in get_registry()
        assert pack.code == pack.spec.code
        assert pack.spec.translation_name
        assert pack.spec.tts_tag


def test_every_pack_has_ui_strings_and_plural_categories() -> None:
    for pack in list_languages():
        assert pack.ui_strings, pack.code
        for key, forms in pack.ui_plurals.items():
            assert forms, f"{pack.code}: empty plural '{key}'"
            assert "other" in forms, f"{pack.code}: plural '{key}' lacks 'other'"


def test_ui_key_parity_between_packs() -> None:
    assert validate_ui_parity() == []


def test_every_pack_defines_levels_one_to_five() -> None:
    for pack in list_languages():
        assert sorted(pack.story_levels) == [1, 2, 3, 4, 5], pack.code
        for level, spec in pack.story_levels.items():
            assert spec.cefr, f"{pack.code}: level {level} lacks CEFR"
            assert spec.sentence_length, f"{pack.code}: level {level} lacks sentence length"
            assert spec.grammar, f"{pack.code}: level {level} lacks grammar"
            assert spec.syntax, f"{pack.code}: level {level} lacks syntax"
            assert spec.vocabulary, f"{pack.code}: level {level} lacks vocabulary"
            assert spec.narrative, f"{pack.code}: level {level} lacks narrative"


def test_story_hints_do_not_fix_a_single_level() -> None:
    for pack in list_languages():
        assert "A2" not in pack.story_hints, pack.code
        assert "B1" not in pack.story_hints, pack.code


def test_story_levels_grow_monotonically() -> None:
    cefr_order = ["A1", "A2", "B1", "B2", "C1"]
    for pack in list_languages():
        levels = [pack.story_levels[level] for level in range(1, 6)]
        assert [spec.cefr for spec in levels] == cefr_order, pack.code
        min_lengths = [int(spec.sentence_length.split("-")[0]) for spec in levels]
        assert min_lengths == sorted(set(min_lengths)), f"{pack.code}: {min_lengths}"
        assert all(spec.grammar for spec in levels), pack.code


def test_unknown_language_is_not_registered() -> None:
    assert is_registered("xx") is False
    assert get_language("xx") is None
    assert language_display_name("xx") == "xx"


def test_known_language_lookup() -> None:
    pack = get_language("ja")
    assert pack is not None
    assert pack.spec.translation_name == "Japanese"
    assert language_display_name("ja") == "Japanese"


def test_load_pack_rejects_missing_package() -> None:
    with pytest.raises(LanguagePackError):
        registry._load_pack("does-not-exist")  # noqa: SLF001


def test_load_ui_rejects_invalid_json(tmp_path: Path) -> None:
    pack_dir = tmp_path / "xx"
    pack_dir.mkdir()
    (pack_dir / "ui.json").write_text("{not json", encoding="utf-8")

    with pytest.raises(LanguagePackError):
        _load_ui(pack_dir)


def test_load_ui_rejects_invalid_strings_shape(tmp_path: Path) -> None:
    pack_dir = tmp_path / "xx"
    pack_dir.mkdir()
    (pack_dir / "ui.json").write_text(json.dumps({"strings": {"a": 1}}), encoding="utf-8")

    with pytest.raises(LanguagePackError):
        _load_ui(pack_dir)


def test_load_ui_parses_strings_and_plurals(tmp_path: Path) -> None:
    pack_dir = tmp_path / "xx"
    pack_dir.mkdir()
    payload = {
        "strings": {"greeting": "hi"},
        "plurals": {"cards": {"one": "{n} card", "other": "{n} cards"}},
    }
    (pack_dir / "ui.json").write_text(json.dumps(payload), encoding="utf-8")

    strings, plurals = _load_ui(pack_dir)

    assert strings == {"greeting": "hi"}
    assert plurals["cards"]["other"] == "{n} cards"
