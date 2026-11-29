import uuid
import random
from typing import Any

from ai_language_tutor.domain.card import Card
from ai_language_tutor.services.gamification.service import GamificationService
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository

from .model import (
    GAP_MARKER,
    MAX_DISTRACTORS,
    SESSION_TYPE_MIXED,
    MATCHING_PAIR_COUNT,
    EXERCISE_SESSION_TYPES,
    ExerciseTask,
    ExerciseType,
)


_INPUT_TYPES = {ExerciseType.FILL_GAP, ExerciseType.SPELLING, ExerciseType.WORD_BUILDER}


def translation_of(card: Card, support_language: str) -> str:
    translations = dict(card.translations or {})
    return (translations.get(support_language) or card.back or "").strip()


def mask_word(text: str, word: str) -> str:
    if not text or not word:
        return text
    lowered = text.lower()
    needle = word.lower()
    pieces: list[str] = []
    index = 0
    while index <= len(lowered) - len(needle):
        found = lowered.find(needle, index)
        if found < 0:
            break
        end = found + len(needle)
        before_ok = found == 0 or not lowered[found - 1].isalnum()
        after_ok = end == len(lowered) or not lowered[end].isalnum()
        if before_ok and after_ok:
            pieces.append(text[index:found])
            pieces.append(GAP_MARKER)
            index = end
        else:
            pieces.append(text[index:end])
            index = end
    pieces.append(text[index:])
    return "".join(pieces)


def display_translation(card: Card, support_language: str) -> str:
    return mask_word(translation_of(card, support_language), card.front or "")


def display_back(card: Card) -> str:
    return mask_word(card.back or "", card.front or "")


def _normalize(value: str) -> str:
    return value.strip().casefold()


def _deterministic_rng(seed: str) -> random.Random:
    return random.Random(seed)  # noqa: S311


def _anagram(word: str, rng: random.Random) -> str:
    letters = list(word)
    rng.shuffle(letters)
    result = "".join(letters)
    if result == word and len(word) > 1:
        rng.shuffle(letters)
        result = "".join(letters)
    return result


def fill_gap_prompt(example: str | None, front: str) -> str | None:
    if not example or not front:
        return None
    lowered = example.lower()
    needle = front.lower()
    start = lowered.find(needle)
    while start >= 0:
        end = start + len(needle)
        before_ok = start == 0 or not lowered[start - 1].isalnum()
        after_ok = end == len(lowered) or not lowered[end].isalnum()
        if before_ok and after_ok:
            return example[:start] + GAP_MARKER + example[end:]
        start = lowered.find(needle, start + 1)
    return None


def _distractor_pool(
    cards: list[Card],
    exclude_card_id: int,
    field: str,
    support_language: str,
) -> list[str]:
    values: list[str] = []
    for card in cards:
        if card.id == exclude_card_id:
            continue
        value = card.front if field == "front" else display_translation(card, support_language)
        if value and value not in values:
            values.append(value)
    return values


def _build_options(correct: str, pool: list[str], rng: random.Random) -> list[str]:
    shuffled = pool[:]
    rng.shuffle(shuffled)
    options = [correct]
    for value in shuffled:
        if len(options) - 1 >= MAX_DISTRACTORS:
            break
        if value == correct or value in options:
            continue
        options.append(value)
    rng.shuffle(options)
    return options


def build_task_for_card(
    card: Card,
    task_type: ExerciseType,
    support_language: str,
    rng: random.Random,
    deck_cards: list[Card],
) -> ExerciseTask | None:
    front = card.front or ""
    task_id = f"{task_type.value}:{card.id}"

    if task_type is ExerciseType.TRANSLATION_CHOICE:
        correct = display_translation(card, support_language)
        pool = _distractor_pool(deck_cards, card.id, "translation", support_language)
        return ExerciseTask(
            task_id=task_id,
            type=task_type,
            prompt=front,
            options=_build_options(correct, pool, rng),
            card_ids=[card.id],
        )

    if task_type is ExerciseType.REVERSE_TRANSLATION:
        pool = _distractor_pool(deck_cards, card.id, "front", support_language)
        return ExerciseTask(
            task_id=task_id,
            type=task_type,
            prompt=display_translation(card, support_language),
            options=_build_options(front, pool, rng),
            card_ids=[card.id],
        )

    if task_type is ExerciseType.FILL_GAP:
        prompt = fill_gap_prompt(card.example, front)
        if prompt is None:
            return None
        return ExerciseTask(task_id=task_id, type=task_type, prompt=prompt, card_ids=[card.id])

    if task_type is ExerciseType.SPELLING:
        return ExerciseTask(task_id=task_id, type=task_type, prompt=front, card_ids=[card.id])

    if task_type is ExerciseType.TRUE_FALSE:
        return build_true_false_task(card, support_language, rng, deck_cards)

    if task_type is ExerciseType.WORD_BUILDER:
        return ExerciseTask(
            task_id=task_id,
            type=task_type,
            prompt=_anagram(front, rng),
            card_ids=[card.id],
        )

    return None


def build_matching_task(cards: list[Card]) -> ExerciseTask:
    sorted_ids = sorted(card.id for card in cards)
    task_id = "matching:" + "-".join(str(card_id) for card_id in sorted_ids)
    pairs = [{"front": card.front or "", "back": display_back(card)} for card in cards]
    return ExerciseTask(
        task_id=task_id,
        type=ExerciseType.MATCHING,
        prompt=None,
        card_ids=sorted_ids,
        pairs=pairs,
    )


def build_true_false_task(
    card: Card,
    support_language: str,
    rng: random.Random,
    deck_cards: list[Card],
) -> ExerciseTask:
    others = [other for other in deck_cards if other.id != card.id]
    donor: Card = card
    if others and rng.random() >= 0.5:
        donor = rng.choice(others)
    presented = display_translation(donor, support_language)
    task_id = f"true_false:{card.id}:{donor.id}"
    return ExerciseTask(
        task_id=task_id,
        type=ExerciseType.TRUE_FALSE,
        prompt=card.front or "",
        card_ids=[card.id],
        pairs=[{"front": card.front or "", "back": presented}],
    )


def parse_task_id(task_id: str) -> tuple[ExerciseType, list[int], int | None] | None:
    parts = task_id.split(":")
    if len(parts) < 2:
        return None
    try:
        task_type = ExerciseType(parts[0])
    except ValueError:
        return None

    if task_type is ExerciseType.MATCHING:
        if len(parts) != 2 or not parts[1]:
            return None
        raw_ids = parts[1].split("-")
        if not raw_ids or len(raw_ids) > MATCHING_PAIR_COUNT:
            return None
        try:
            card_ids = [int(part) for part in raw_ids]
        except ValueError:
            return None
        return (task_type, card_ids, None)

    if task_type is ExerciseType.TRUE_FALSE:
        if len(parts) != 3:
            return None
        try:
            card_id = int(parts[1])
            donor_id = int(parts[2])
        except ValueError:
            return None
        return (task_type, [card_id], donor_id)

    if len(parts) != 2:
        return None
    try:
        card_id = int(parts[1])
    except ValueError:
        return None
    return (task_type, [card_id], None)


def correct_answer_value(
    task_type: ExerciseType,
    card_ids: list[int],
    donor_id: int | None,
    cards_by_id: dict[int, Card],
    support_language: str,
) -> Any | None:
    cards: list[Card] = []
    for card_id in card_ids:
        card = cards_by_id.get(card_id)
        if card is None:
            return None
        cards.append(card)

    if task_type is ExerciseType.MATCHING:
        return [{"front": card.front or "", "back": display_back(card)} for card in cards]

    card = cards[0]
    if task_type is ExerciseType.TRANSLATION_CHOICE:
        return display_translation(card, support_language)
    if task_type is ExerciseType.REVERSE_TRANSLATION:
        return card.front or ""
    if task_type in _INPUT_TYPES:
        return card.front or ""
    if task_type is ExerciseType.TRUE_FALSE:
        return "true" if donor_id == card.id else "false"
    return None


def is_answer_correct(task_type: ExerciseType, answer: Any, correct: Any) -> bool:
    if task_type is ExerciseType.MATCHING:
        if not isinstance(answer, list) or not isinstance(correct, list):
            return False
        correct_map = {
            _normalize(pair["front"]): _normalize(pair["back"])
            for pair in correct
            if isinstance(pair, dict) and "front" in pair and "back" in pair
        }
        if len(answer) != len(correct_map):
            return False
        for pair in answer:
            if not isinstance(pair, dict):
                return False
            front = _normalize(str(pair.get("front", "")))
            back = _normalize(str(pair.get("back", "")))
            if correct_map.get(front) != back:
                return False
        return True

    if task_type in _INPUT_TYPES or task_type is ExerciseType.TRUE_FALSE:
        return _normalize(str(answer)) == _normalize(str(correct))
    return str(answer).strip() == str(correct).strip()


class ExerciseSessionService:
    def __init__(
        self,
        card_repository: CardRepository,
        deck_repository: DeckRepository,
        gamification_service: GamificationService,
    ) -> None:
        self._card_repository = card_repository
        self._deck_repository = deck_repository
        self._gamification_service = gamification_service

    async def build_session(
        self,
        user_id: str,
        deck_id: int,
        session_type: str,
        limit: int,
        support_language: str,
    ) -> dict[str, Any] | None:
        if session_type not in EXERCISE_SESSION_TYPES:
            return None
        if await self._deck_repository.get_by_id(deck_id, user_id) is None:
            return None
        cards = await self._card_repository.fetch_all(deck_id=deck_id)
        session_id = str(uuid.uuid4())
        ordered_cards = self._shuffle_cards(cards, session_id)
        tasks = self._compose_tasks(ordered_cards, session_type, limit, session_id, support_language)
        return {"session_id": session_id, "tasks": [task.to_dict() for task in tasks]}

    async def check_answer(
        self,
        user_id: str,
        deck_id: int,
        task_id: str,
        answer: Any,
        support_language: str,
    ) -> dict[str, Any] | None:
        if await self._deck_repository.get_by_id(deck_id, user_id) is None:
            return None
        parsed = parse_task_id(task_id)
        if parsed is None:
            return None
        task_type, card_ids, donor_id = parsed

        needed_ids = set(card_ids)
        if donor_id is not None:
            needed_ids.add(donor_id)
        cards_by_id: dict[int, Card] = {}
        for needed_id in needed_ids:
            card = await self._card_repository.get_by_id(needed_id)
            if card is None or card.deck_id != deck_id:
                return None
            cards_by_id[needed_id] = card

        correct = correct_answer_value(task_type, card_ids, donor_id, cards_by_id, support_language)
        if correct is None:
            return None
        return {
            "correct": is_answer_correct(task_type, answer, correct),
            "correct_answer": correct,
        }

    async def complete_session(self, user_id: str, deck_id: int, session_id: str) -> dict[str, Any] | None:
        if await self._deck_repository.get_by_id(deck_id, user_id) is None:
            return None
        xp_gained = await self._gamification_service.award_exercise_session(user_id, session_id)
        return {"xp_gained": xp_gained}

    @staticmethod
    def _shuffle_cards(cards: list[Card], session_id: str) -> list[Card]:
        shuffled = list(cards)
        _deterministic_rng(f"{session_id}:cards").shuffle(shuffled)
        return shuffled

    def _compose_tasks(
        self,
        cards: list[Card],
        session_type: str,
        limit: int,
        session_id: str,
        support_language: str,
    ) -> list[ExerciseTask]:
        if session_type == SESSION_TYPE_MIXED:
            return self._compose_mixed(cards, limit, session_id, support_language)
        task_type = ExerciseType(session_type)
        if task_type is ExerciseType.MATCHING:
            return self._compose_matching(cards, limit)
        return self._compose_single_type(cards, task_type, limit, session_id, support_language)

    def _compose_single_type(
        self,
        cards: list[Card],
        task_type: ExerciseType,
        limit: int,
        session_id: str,
        support_language: str,
    ) -> list[ExerciseTask]:
        tasks: list[ExerciseTask] = []
        for card in cards:
            if len(tasks) >= limit:
                break
            rng = _deterministic_rng(f"{session_id}:{task_type.value}:{card.id}")
            task = build_task_for_card(card, task_type, support_language, rng, cards)
            if task is not None:
                tasks.append(task)
        return tasks

    def _compose_matching(self, cards: list[Card], limit: int) -> list[ExerciseTask]:
        tasks: list[ExerciseTask] = []
        max_cards = min(limit * MATCHING_PAIR_COUNT, len(cards))
        index = 0
        while index < max_cards and len(tasks) < limit:
            chunk = cards[index : index + MATCHING_PAIR_COUNT]
            if len(chunk) < 2:
                break
            tasks.append(build_matching_task(chunk))
            index += len(chunk)
        return tasks

    def _compose_mixed(
        self,
        cards: list[Card],
        limit: int,
        session_id: str,
        support_language: str,
    ) -> list[ExerciseTask]:
        types: list[ExerciseType] = list(ExerciseType)
        _deterministic_rng(f"{session_id}:types").shuffle(types)
        tasks: list[ExerciseTask] = []
        card_index = 0
        type_index = 0
        while len(tasks) < limit and card_index < len(cards):
            task_type = types[type_index % len(types)]
            type_index += 1
            if task_type is ExerciseType.MATCHING:
                chunk = cards[card_index : card_index + MATCHING_PAIR_COUNT]
                if len(chunk) < 2:
                    break
                tasks.append(build_matching_task(chunk))
                card_index += len(chunk)
                continue
            card = cards[card_index]
            card_index += 1
            rng = _deterministic_rng(f"{session_id}:{task_type.value}:{card.id}")
            task = build_task_for_card(card, task_type, support_language, rng, cards)
            if task is not None:
                tasks.append(task)
        return tasks
