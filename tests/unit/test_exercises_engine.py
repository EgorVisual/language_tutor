import random
from typing import cast

from ai_language_tutor.domain.card import Card
from ai_language_tutor.services.exercises.model import ExerciseType
from ai_language_tutor.services.exercises.service import (
    mask_word,
    display_back,
    parse_task_id,
    translation_of,
    fill_gap_prompt,
    is_answer_correct,
    build_matching_task,
    build_task_for_card,
    display_translation,
    correct_answer_value,
    build_true_false_task,
)


def _card(
    card_id: int,
    front: str,
    back: str = "back",
    translations: dict[str, str] | None = None,
    example: str | None = None,
) -> Card:
    return Card(id=card_id, front=front, back=back, translations=translations or {}, example=example)


def _rng(seed: str = "s") -> random.Random:
    return random.Random(seed)  # noqa: S311


def test_translation_of_prefers_support_language_then_back() -> None:
    assert translation_of(_card(1, "apple", back="яблоко", translations={"ru": "яблоко"}), "ru") == "яблоко"
    assert translation_of(_card(2, "dog", back="собака"), "ru") == "собака"
    assert translation_of(_card(3, "cat", back="кот", translations={"de": "Katze"}), "ru") == "кот"


def test_translation_choice_builds_options_with_distractors() -> None:
    cards = [
        _card(1, "apple", back="яблоко", translations={"ru": "яблоко"}),
        _card(2, "dog", back="собака", translations={"ru": "собака"}),
        _card(3, "cat", back="кот", translations={"ru": "кот"}),
        _card(4, "bird", back="птица", translations={"ru": "птица"}),
        _card(5, "fish", back="рыба", translations={"ru": "рыба"}),
    ]
    task = build_task_for_card(cards[0], ExerciseType.TRANSLATION_CHOICE, "ru", _rng(), cards)

    assert task is not None
    assert task.type is ExerciseType.TRANSLATION_CHOICE
    assert task.task_id == "translation_choice:1"
    assert task.prompt == "apple"
    assert task.options is not None
    assert "яблоко" in task.options
    assert len(task.options) <= 4
    assert len(task.options) == len(set(task.options))


def test_reverse_translation_builds_front_options() -> None:
    cards = [
        _card(1, "apple", back="яблоко", translations={"ru": "яблоко"}),
        _card(2, "dog", back="собака", translations={"ru": "собака"}),
    ]
    task = build_task_for_card(cards[0], ExerciseType.REVERSE_TRANSLATION, "ru", _rng(), cards)

    assert task is not None
    assert task.prompt == "яблоко"
    assert task.options is not None
    assert "apple" in task.options


def test_small_deck_yields_available_options_only() -> None:
    cards = [_card(1, "apple", back="яблоко", translations={"ru": "яблоко"})]
    task = build_task_for_card(cards[0], ExerciseType.TRANSLATION_CHOICE, "ru", _rng(), cards)

    assert task is not None
    assert task.options == ["яблоко"]


def test_fill_gap_skips_card_without_example() -> None:
    cards = [_card(1, "apple", back="яблоко")]
    task = build_task_for_card(cards[0], ExerciseType.FILL_GAP, "ru", _rng(), cards)
    assert task is None


def test_fill_gap_prompt_replaces_word() -> None:
    assert fill_gap_prompt("I eat an apple every day.", "apple") == "I eat an ____ every day."
    assert fill_gap_prompt("The cat sleeps.", "dog") is None
    assert fill_gap_prompt(None, "apple") is None


def test_fill_gap_uses_word_boundaries() -> None:
    assert fill_gap_prompt("This is a test.", "is") == "This ____ a test."


def test_spelling_task_has_front_prompt() -> None:
    cards = [_card(1, "apple", back="яблоко")]
    task = build_task_for_card(cards[0], ExerciseType.SPELLING, "ru", _rng(), cards)

    assert task is not None
    assert task.prompt == "apple"
    assert task.options is None


def test_word_builder_anagram_is_permutation() -> None:
    cards = [_card(1, "apple", back="яблоко")]
    task = build_task_for_card(cards[0], ExerciseType.WORD_BUILDER, "ru", _rng(), cards)

    assert task is not None
    assert task.prompt is not None
    assert sorted(task.prompt) == sorted("apple")


def test_true_false_task_encodes_donor() -> None:
    cards = [
        _card(1, "apple", back="яблоко", translations={"ru": "яблоко"}),
        _card(2, "dog", back="собака", translations={"ru": "собака"}),
    ]
    task = build_true_false_task(cards[0], "ru", _rng(), cards)

    assert task.type is ExerciseType.TRUE_FALSE
    assert task.task_id.startswith("true_false:1:")
    assert task.prompt == "apple"
    assert task.pairs is not None
    assert task.pairs[0]["front"] == "apple"
    assert task.pairs[0]["back"] in {"яблоко", "собака"}


def test_matching_task_builds_sorted_ids_and_pairs() -> None:
    cards = [
        _card(3, "cat", back="кот"),
        _card(1, "apple", back="яблоко"),
    ]
    task = build_matching_task(cards)

    assert task.type is ExerciseType.MATCHING
    assert task.task_id == "matching:1-3"
    assert task.card_ids == [1, 3]
    assert task.pairs == [{"front": "cat", "back": "кот"}, {"front": "apple", "back": "яблоко"}]


def test_parse_task_id_single_matching_and_true_false() -> None:
    assert parse_task_id("translation_choice:42") == (ExerciseType.TRANSLATION_CHOICE, [42], None)
    assert parse_task_id("matching:1-3-9") == (ExerciseType.MATCHING, [1, 3, 9], None)
    assert parse_task_id("true_false:7:8") == (ExerciseType.TRUE_FALSE, [7], 8)
    assert parse_task_id("bogus:1") is None
    assert parse_task_id("translation_choice:x") is None


def test_parse_task_id_rejects_oversized_matching() -> None:
    assert parse_task_id("matching:1-2-3-4-5") is None
    assert parse_task_id("matching:") is None


def test_correct_answer_value_for_single_and_matching() -> None:
    cards = [
        _card(1, "apple", back="яблоко", translations={"ru": "яблоко"}),
        _card(2, "dog", back="собака", translations={"ru": "собака"}),
    ]
    by_id = {card.id: card for card in cards}

    assert correct_answer_value(ExerciseType.TRANSLATION_CHOICE, [1], None, by_id, "ru") == "яблоко"
    assert correct_answer_value(ExerciseType.REVERSE_TRANSLATION, [1], None, by_id, "ru") == "apple"
    assert correct_answer_value(ExerciseType.SPELLING, [1], None, by_id, "ru") == "apple"
    assert correct_answer_value(ExerciseType.TRUE_FALSE, [1], 1, by_id, "ru") == "true"
    assert correct_answer_value(ExerciseType.TRUE_FALSE, [1], 2, by_id, "ru") == "false"
    assert correct_answer_value(ExerciseType.MATCHING, [1, 2], None, by_id, "ru") == [
        {"front": "apple", "back": "яблоко"},
        {"front": "dog", "back": "собака"},
    ]
    assert correct_answer_value(ExerciseType.TRANSLATION_CHOICE, [99], None, by_id, "ru") is None


def test_is_answer_correct_ignores_case_for_input_types() -> None:
    assert is_answer_correct(ExerciseType.SPELLING, "Apple", "apple") is True
    assert is_answer_correct(ExerciseType.SPELLING, "  apple ", "apple") is True
    assert is_answer_correct(ExerciseType.FILL_GAP, "dog", "apple") is False
    assert is_answer_correct(ExerciseType.TRUE_FALSE, "TRUE", "true") is True


def test_is_answer_correct_matches_choice_by_exact_value() -> None:
    assert is_answer_correct(ExerciseType.TRANSLATION_CHOICE, "яблоко", "яблоко") is True
    assert is_answer_correct(ExerciseType.TRANSLATION_CHOICE, "собака", "яблоко") is False


def test_is_answer_correct_matching_pairs_order_independent() -> None:
    correct = [{"front": "apple", "back": "яблоко"}, {"front": "dog", "back": "собака"}]
    answer = [{"front": "dog", "back": "собака"}, {"front": "apple", "back": "яблоко"}]
    assert is_answer_correct(ExerciseType.MATCHING, answer, correct) is True

    wrong = [{"front": "apple", "back": "собака"}, {"front": "dog", "back": "яблоко"}]
    assert is_answer_correct(ExerciseType.MATCHING, wrong, correct) is False

    incomplete = [{"front": "apple", "back": "яблоко"}]
    assert is_answer_correct(ExerciseType.MATCHING, incomplete, correct) is False


class _StubRng:
    def __init__(self, value: float) -> None:
        self._value = value

    def random(self) -> float:
        return self._value

    def choice(self, seq: list[Card]) -> Card:
        return seq[0]


def test_mask_word_hides_word_boundary_occurrences() -> None:
    assert mask_word("apple is a fruit", "apple") == "____ is a fruit"
    assert mask_word("Apple and apple", "apple") == "____ and ____"
    assert mask_word("pineapple is tasty", "apple") == "pineapple is tasty"
    assert mask_word("nothing here", "apple") == "nothing here"
    assert mask_word("", "apple") == ""
    assert mask_word("apple", "") == "apple"


def test_display_back_masks_own_front_in_definition() -> None:
    assert display_back(_card(1, "run", back="to run quickly")) == "to ____ quickly"
    assert display_back(_card(2, "apple", back="a round fruit")) == "a round fruit"


def test_display_translation_masks_front_when_falling_back_to_back() -> None:
    assert display_translation(_card(1, "run", back="to run quickly"), "ru") == "to ____ quickly"
    translated = _card(2, "apple", back="apple: a fruit", translations={"ru": "яблоко"})
    assert display_translation(translated, "ru") == "яблоко"


def test_translation_choice_masks_front_in_correct_option() -> None:
    cards = [
        _card(1, "run", back="to run quickly"),
        _card(2, "walk", back="to move on foot"),
    ]
    task = build_task_for_card(cards[0], ExerciseType.TRANSLATION_CHOICE, "ru", _rng(), cards)

    assert task is not None
    assert "to ____ quickly" in (task.options or [])


def test_true_false_generates_false_pair_when_swap_decided() -> None:
    cards = [_card(1, "apple", back="яблоко"), _card(2, "dog", back="собака")]
    task = build_true_false_task(cards[0], "ru", cast(random.Random, _StubRng(0.9)), cards)
    by_id = {1: cards[0], 2: cards[1]}

    assert task.task_id == "true_false:1:2"
    assert correct_answer_value(ExerciseType.TRUE_FALSE, [1], 2, by_id, "ru") == "false"


def test_true_false_generates_true_pair_when_no_swap() -> None:
    cards = [_card(1, "apple", back="яблоко"), _card(2, "dog", back="собака")]
    task = build_true_false_task(cards[0], "ru", cast(random.Random, _StubRng(0.1)), cards)
    by_id = {1: cards[0], 2: cards[1]}

    assert task.task_id == "true_false:1:1"
    assert correct_answer_value(ExerciseType.TRUE_FALSE, [1], 1, by_id, "ru") == "true"
