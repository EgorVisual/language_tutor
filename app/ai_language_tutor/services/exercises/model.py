from enum import StrEnum
from typing import Any
from dataclasses import field, dataclass


class ExerciseType(StrEnum):
    TRANSLATION_CHOICE = "translation_choice"
    REVERSE_TRANSLATION = "reverse_translation"
    FILL_GAP = "fill_gap"
    SPELLING = "spelling"
    MATCHING = "matching"
    TRUE_FALSE = "true_false"
    WORD_BUILDER = "word_builder"


SESSION_TYPE_MIXED = "mixed"

EXERCISE_SESSION_TYPES: frozenset[str] = frozenset({SESSION_TYPE_MIXED} | {member.value for member in ExerciseType})

MATCHING_PAIR_COUNT = 4
MAX_DISTRACTORS = 3
GAP_MARKER: str = "____"


@dataclass
class ExerciseTask:
    task_id: str
    type: ExerciseType
    prompt: str | None
    options: list[str] | None = None
    card_ids: list[int] = field(default_factory=list)
    pairs: list[dict[str, str]] | None = None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "task_id": self.task_id,
            "type": self.type.value,
            "prompt": self.prompt,
        }
        if self.options is not None:
            data["options"] = self.options
        if self.card_ids:
            data["card_ids"] = self.card_ids
        if self.pairs is not None:
            data["pairs"] = self.pairs
        return data
