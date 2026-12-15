import uuid
import random
from typing import Any

from core.cache import Cache
from core.config import SETTINGS
from ai_language_tutor.domain.card import Card
from ai_language_tutor.domain.difficulty import again_percent
from ai_language_tutor.domain.ai_economy.model import DEFAULT_SENTENCE_GRADING_SESSION_LIMIT
from ai_language_tutor.services.gamification.service import GamificationService
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository
from ai_language_tutor.domain.repositories.ai_economy_repository import AiEconomyRepository
from ai_language_tutor.services.exercises.sentence_grading.service import (
    SentenceGradingError,
    SentenceGradingService,
    sentence_grade_cache_key,
)

from .model import (
    GAP_MARKER,
    MAX_DISTRACTORS,
    MATCHING_PAIR_COUNT,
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


def _card_weight(card: Card) -> float:
    pct = again_percent(card.review_count, card.lapses)
    return 1.0 + (pct or 0) / 100.0


def _reviewed_cards(cards: list[Card]) -> list[Card]:
    return [card for card in cards if card.review_count > 0]


def _anagram(word: str, rng: random.Random) -> str:
    letters = list(word)
    rng.shuffle(letters)
    if "".join(letters) == word:
        first = letters[0]
        for index in range(1, len(letters)):
            if letters[index] != first:
                letters[0], letters[index] = letters[index], letters[0]
                break
    return "".join(letters)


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
        prompt = fill_gap_prompt(card.example, front) or f"{GAP_MARKER} — {display_translation(card, support_language)}"
        return ExerciseTask(task_id=task_id, type=task_type, prompt=prompt, card_ids=[card.id])

    if task_type is ExerciseType.SPELLING:
        return ExerciseTask(task_id=task_id, type=task_type, prompt=front, card_ids=[card.id])

    if task_type is ExerciseType.WORD_BUILDER:
        if len(set(front)) <= 1:
            return None
        return ExerciseTask(
            task_id=task_id,
            type=task_type,
            prompt=_anagram(front, rng),
            card_ids=[card.id],
        )

    if task_type is ExerciseType.SENTENCE_COMPOSITION:
        return ExerciseTask(task_id=task_id, type=task_type, prompt=front, card_ids=[card.id])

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


def parse_task_id(task_id: str) -> tuple[ExerciseType, list[int]] | None:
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
        return (task_type, card_ids)

    if len(parts) != 2:
        return None
    try:
        card_id = int(parts[1])
    except ValueError:
        return None
    return (task_type, [card_id])


def correct_answer_value(
    task_type: ExerciseType,
    card_ids: list[int],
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

    if task_type in _INPUT_TYPES:
        return _normalize(str(answer)) == _normalize(str(correct))
    return str(answer).strip() == str(correct).strip()


def sentence_grade_result(
    verdict: str,
    hint: str,
    errors: tuple[str, ...] | list[str] = (),
    rule: str = "",
    corrected_sentence: str = "",
    natural_variant: str | None = None,
) -> dict[str, Any]:
    return {
        "correct": verdict in {"correct", "partial"},
        "correct_answer": corrected_sentence or None,
        "verdict": verdict,
        "hint": hint,
        "errors": list(errors),
        "rule": rule,
        "natural_variant": natural_variant,
    }


def cap_sentence_tasks(tasks: list[ExerciseTask], limit: int) -> list[ExerciseTask]:
    result: list[ExerciseTask] = []
    sentence_count = 0
    for task in tasks:
        if task.type is ExerciseType.SENTENCE_COMPOSITION:
            if sentence_count >= limit:
                continue
            sentence_count += 1
        result.append(task)
    return result


class ExerciseSessionService:
    def __init__(
        self,
        card_repository: CardRepository,
        deck_repository: DeckRepository,
        gamification_service: GamificationService,
        sentence_grading_service: SentenceGradingService | None = None,
        ai_economy_repository: AiEconomyRepository | None = None,
        cache: Cache | None = None,
    ) -> None:
        self._card_repository = card_repository
        self._deck_repository = deck_repository
        self._gamification_service = gamification_service
        self._sentence_grading_service = sentence_grading_service
        self._ai_economy_repository = ai_economy_repository
        self._cache = cache

    async def build_session(
        self,
        user_id: str,
        deck_id: int,
        selected_types: list[ExerciseType],
        limit: int,
        support_language: str,
    ) -> dict[str, Any] | None:
        if await self._deck_repository.get_by_id(deck_id, user_id) is None:
            return None
        cards = _reviewed_cards(await self._card_repository.fetch_all(deck_id=deck_id))
        session_id = str(uuid.uuid4())
        if not cards:
            return {"session_id": session_id, "tasks": []}
        ordered_cards = self._weighted_order_cards(cards, session_id)
        tasks = self._compose_tasks(ordered_cards, selected_types, limit, session_id, support_language)
        if ExerciseType.SENTENCE_COMPOSITION in selected_types:
            session_limit = await self._sentence_grading_session_limit()
            tasks = cap_sentence_tasks(tasks, session_limit)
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
        task_type, card_ids = parsed

        cards_by_id: dict[int, Card] = {}
        for card_id in card_ids:
            card = await self._card_repository.get_by_id(card_id)
            if card is None or card.deck_id != deck_id:
                return None
            cards_by_id[card_id] = card

        if task_type is ExerciseType.SENTENCE_COMPOSITION:
            return await self._check_sentence_composition(user_id, cards_by_id, answer, support_language)

        correct = correct_answer_value(task_type, card_ids, cards_by_id, support_language)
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

    async def sentence_grading_availability(self, user_id: str, deck_id: int) -> dict[str, Any] | None:
        if await self._deck_repository.get_by_id(deck_id, user_id) is None:
            return None
        enabled = True
        available = True
        if self._ai_economy_repository is not None:
            settings = await self._ai_economy_repository.get_settings()
            enabled = settings.sentence_grading_enabled
            available = enabled
            if enabled:
                daily_count = await self._ai_economy_repository.get_daily_count(user_id)
                available = daily_count < settings.sentence_grading_daily_limit
        return {"sentence_grading_enabled": enabled, "sentence_grading_available": available}

    async def _sentence_grading_session_limit(self) -> int:
        if self._ai_economy_repository is None:
            return int(DEFAULT_SENTENCE_GRADING_SESSION_LIMIT)
        settings = await self._ai_economy_repository.get_settings()
        return int(settings.sentence_grading_session_limit)

    async def _check_sentence_composition(
        self,
        user_id: str,
        cards_by_id: dict[int, Card],
        answer: Any,
        support_language: str,
    ) -> dict[str, Any]:
        if self._ai_economy_repository is None or self._sentence_grading_service is None:
            return {"error": "unavailable"}

        settings = await self._ai_economy_repository.get_settings()
        if not settings.sentence_grading_enabled:
            return {"error": "unavailable"}
        if await self._ai_economy_repository.get_daily_count(user_id) >= settings.sentence_grading_daily_limit:
            return {"error": "unavailable"}

        card = next(iter(cards_by_id.values()))
        word = card.front or ""
        sentence = str(answer).strip()
        cache_key = f"llm:grade:{sentence_grade_cache_key(word, sentence, support_language)}"

        if self._cache is not None:
            cached = await self._cache.get_json(cache_key)
            if cached is not None:
                return sentence_grade_result(
                    str(cached.get("verdict", "")),
                    str(cached.get("hint", "")),
                    tuple(cached.get("errors") or []),
                    str(cached.get("rule", "") or ""),
                    str(cached.get("corrected_sentence", "") or ""),
                    cached.get("natural_variant"),
                )

        try:
            grade = await self._sentence_grading_service.grade(word, sentence, support_language)
        except SentenceGradingError:
            return {"error": "llm_failed"}

        if self._cache is not None:
            await self._cache.set_json(
                cache_key,
                {
                    "verdict": grade.verdict,
                    "hint": grade.hint,
                    "errors": list(grade.errors),
                    "rule": grade.rule,
                    "corrected_sentence": grade.corrected_sentence,
                    "natural_variant": grade.natural_variant,
                },
                SETTINGS.REDIS.LLM_TTL_SECONDS,
            )
        await self._ai_economy_repository.increment_daily_count(user_id)
        return sentence_grade_result(
            grade.verdict,
            grade.hint,
            grade.errors,
            grade.rule,
            grade.corrected_sentence,
            grade.natural_variant,
        )

    @staticmethod
    def _weighted_order_cards(cards: list[Card], session_id: str) -> list[Card]:
        rng = _deterministic_rng(f"{session_id}:cards")
        return sorted(cards, key=lambda c: rng.random() ** (1.0 / _card_weight(c)), reverse=True)

    def _compose_tasks(
        self,
        cards: list[Card],
        selected_types: list[ExerciseType],
        limit: int,
        session_id: str,
        support_language: str,
    ) -> list[ExerciseTask]:
        if len(selected_types) == 1:
            task_type = selected_types[0]
            if task_type is ExerciseType.MATCHING:
                return self._compose_matching(cards, limit)
            return self._compose_single_type(cards, task_type, limit, session_id, support_language)
        return self._compose_mixed(cards, selected_types, limit, session_id, support_language)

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
        selected_types: list[ExerciseType],
        limit: int,
        session_id: str,
        support_language: str,
    ) -> list[ExerciseTask]:
        if not selected_types:
            return []
        types: list[ExerciseType] = list(selected_types)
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
