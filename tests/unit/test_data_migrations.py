"""Unit-тесты чистых функций конвертации данных миграции."""

import pytest

from ai_language_tutor.domain.data_migrations import (
    sentences_to_legacy_sentences,
    sentences_to_text_translation,
    translation_to_translations,
    translations_to_legacy_translation,
)


class TestTranslationConversions:
    def test_translation_to_translations_wraps_value(self):
        assert translation_to_translations("здравствуй") == {"ru": "здравствуй"}

    def test_translation_to_translations_uses_target_language(self):
        assert translation_to_translations("hello", "en") == {"en": "hello"}

    def test_translation_to_translations_for_none_returns_empty(self):
        assert translation_to_translations(None) == {}

    def test_translation_to_translations_keeps_empty_string(self):
        assert translation_to_translations("") == {"ru": ""}

    def test_translations_to_legacy_translation_reads_language(self):
        assert translations_to_legacy_translation({"ru": "здравствуй"}) == "здравствуй"

    def test_translations_to_legacy_translation_reads_other_language(self):
        assert translations_to_legacy_translation({"de": "hallo"}, "de") == "hallo"

    def test_translations_to_legacy_translation_for_missing_language(self):
        assert translations_to_legacy_translation({"de": "hallo"}) is None

    def test_translations_to_legacy_translation_for_empty_dict(self):
        assert translations_to_legacy_translation({}) is None

    def test_translations_to_legacy_translation_for_none(self):
        assert translations_to_legacy_translation(None) is None

    def test_roundtrip_preserves_legacy_value(self):
        legacy = "здравствуй"
        assert translations_to_legacy_translation(translation_to_translations(legacy)) == legacy


class TestSentencesConversions:
    def test_legacy_sentences_are_converted(self):
        legacy = [{"en": "Hello world.", "ru": "Привет мир."}]
        assert sentences_to_text_translation(legacy) == [
            {"text": "Hello world.", "translation": "Привет мир."}
        ]

    def test_new_sentences_are_kept_as_is(self):
        current = [{"text": "Hello world.", "translation": "Привет мир."}]
        assert sentences_to_text_translation(current) == current

    def test_new_sentences_to_legacy(self):
        current = [{"text": "Hello world.", "translation": "Привет мир."}]
        assert sentences_to_legacy_sentences(current) == [{"en": "Hello world.", "ru": "Привет мир."}]

    def test_legacy_sentences_are_kept_as_is(self):
        legacy = [{"en": "Hello world.", "ru": "Привет мир."}]
        assert sentences_to_legacy_sentences(legacy) == legacy

    def test_empty_input_returns_empty_list(self):
        assert sentences_to_text_translation([]) == []
        assert sentences_to_text_translation(None) == []
        assert sentences_to_legacy_sentences([]) == []
        assert sentences_to_legacy_sentences(None) == []

    def test_non_mapping_items_are_skipped(self):
        assert sentences_to_text_translation(["broken", {"en": "a", "ru": "b"}]) == [
            {"text": "a", "translation": "b"}
        ]

    def test_missing_keys_become_empty_strings(self):
        assert sentences_to_text_translation([{"en": "Hello"}]) == [{"text": "Hello", "translation": ""}]

    def test_roundtrip_preserves_values(self):
        legacy = [{"en": "Hello world.", "ru": "Привет мир."}]
        assert sentences_to_legacy_sentences(sentences_to_text_translation(legacy)) == legacy


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, {}),
        ("", {"ru": ""}),
        ("x", {"ru": "x"}),
    ],
)
def test_translation_to_translations_parametrized(value, expected):
    assert translation_to_translations(value) == expected
