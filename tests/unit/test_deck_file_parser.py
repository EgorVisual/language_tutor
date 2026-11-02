import json
from collections.abc import Sequence

import pytest
from ai_language_tutor.services.decks.utils.deck_file_parser import DeckFileParser


def build_file(cards: Sequence[object], **overrides: object) -> bytes:
    payload: dict[str, object] = {
        "format": "language-tutor-deck",
        "version": 1,
        "exported_at": "2026-10-19T12:00:00+03:00",
        "deck": {"name": "Test Deck"},
        "included_fields": ["front", "back"],
        "cards": cards,
    }
    payload.update(overrides)
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


def test_parses_valid_file() -> None:
    content = build_file(
        [
            {"front": "abate", "back": "уменьшаться", "example": "The storm abated."},
            {"front": "keen", "back": "острый", "difficulty": 7},
        ]
    )

    result = DeckFileParser(content).parse()

    assert result.total == 2
    assert len(result.cards) == 2
    assert result.cards[0].front == "abate"
    assert result.cards[0].example == "The storm abated."
    assert result.cards[1].difficulty == 7
    assert result.parse_errors == []


def test_strips_whitespace_and_blanks_optional_fields() -> None:
    content = build_file([{"front": "  word  ", "back": "  meaning ", "example": "   "}])

    result = DeckFileParser(content).parse()

    assert result.cards[0].front == "word"
    assert result.cards[0].back == "meaning"
    assert result.cards[0].example is None


def test_unknown_keys_are_ignored() -> None:
    content = build_file(
        [{"front": "word", "back": "meaning", "unknown_field": "x", "id": 42}],
        extra_root_key="ignored",
    )

    result = DeckFileParser(content).parse()

    assert len(result.cards) == 1
    assert result.parse_errors == []


def test_empty_cards_is_valid() -> None:
    result = DeckFileParser(build_file([])).parse()

    assert result.cards == []
    assert result.total == 0
    assert result.parse_errors == []


def test_rejects_unknown_format() -> None:
    with pytest.raises(ValueError, match="unknown format"):
        DeckFileParser(build_file([], format="anki")).parse()


def test_rejects_unsupported_version() -> None:
    with pytest.raises(ValueError, match="Unsupported deck file version"):
        DeckFileParser(build_file([], version=2)).parse()


def test_rejects_invalid_json() -> None:
    with pytest.raises(ValueError, match="Invalid deck file"):
        DeckFileParser(b"not json").parse()


def test_rejects_non_object_root() -> None:
    with pytest.raises(ValueError, match="root must be a JSON object"):
        DeckFileParser(json.dumps([1, 2, 3]).encode()).parse()


def test_rejects_non_list_cards() -> None:
    payload = json.loads(build_file([]).decode())
    payload["cards"] = {"front": "word"}

    with pytest.raises(ValueError, match="'cards' must be a list"):
        DeckFileParser(json.dumps(payload).encode()).parse()


def test_rejects_too_many_cards() -> None:
    cards = [{"front": f"w{i}", "back": "m"} for i in range(100_001)]

    with pytest.raises(ValueError, match="too many cards"):
        DeckFileParser(build_file(cards)).parse()


def test_skips_cards_without_required_fields() -> None:
    content = build_file(
        [
            {"front": "ok", "back": "good"},
            {"front": "", "back": "missing front"},
            {"front": "missing back"},
            {"back": "no front"},
        ]
    )

    result = DeckFileParser(content).parse()

    assert result.total == 4
    assert len(result.cards) == 1
    assert len(result.parse_errors) == 3


def test_rejects_too_long_fields() -> None:
    content = build_file(
        [
            {"front": "x" * 501, "back": "ok"},
            {"front": "ok", "back": "y" * 2001},
        ]
    )

    result = DeckFileParser(content).parse()

    assert len(result.cards) == 0
    assert len(result.parse_errors) == 2


def test_rejects_invalid_optional_field_type() -> None:
    content = build_file([{"front": "word", "back": "meaning", "example": 42}])

    result = DeckFileParser(content).parse()

    assert len(result.cards) == 0
    assert "example" in result.parse_errors[0]


def test_rejects_invalid_difficulty() -> None:
    content = build_file(
        [
            {"front": "a", "back": "b", "difficulty": "high"},
            {"front": "c", "back": "d", "difficulty": 11},
            {"front": "e", "back": "f", "difficulty": True},
        ]
    )

    result = DeckFileParser(content).parse()

    assert len(result.cards) == 0
    assert len(result.parse_errors) == 3


def test_accepts_utf8_bom() -> None:
    content = b"\xef\xbb\xbf" + build_file([{"front": "word", "back": "meaning"}])

    result = DeckFileParser(content).parse()

    assert len(result.cards) == 1
