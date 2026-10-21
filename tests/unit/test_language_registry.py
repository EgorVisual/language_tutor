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
