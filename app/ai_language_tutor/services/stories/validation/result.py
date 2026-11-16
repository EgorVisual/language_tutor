from enum import StrEnum
from dataclasses import field, dataclass


class ViolationType(StrEnum):
    MISSING_TARGET_WORD = "missing_target_word"
    LEMMA_REPEAT = "lemma_repeat"
    SENTENCE_START_REPEAT = "sentence_start_repeat"
    INCOMPLETE = "incomplete"
    SIZE_OUT_OF_RANGE = "size_out_of_range"


@dataclass(frozen=True)
class Violation:
    type: ViolationType
    description: str
    details: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ValidationResult:
    violations: list[Violation] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return not self.violations

    @property
    def violation_count(self) -> int:
        return len(self.violations)

    def to_feedback(self) -> str:
        lines: list[str] = []
        for violation in self.violations:
            line = violation.description
            if violation.details:
                line = f"{line} ({', '.join(violation.details[:5])})"
            lines.append(f"- {line}")
        return "\n".join(lines)
