import re
from collections import Counter

from ai_language_tutor.services.stories.validation.result import Violation, ViolationType, ValidationResult


LEMMA_REPEAT_LIMIT = 2

STOPWORDS: frozenset[str] = frozenset(
    {
        "a",
        "an",
        "the",
        "of",
        "in",
        "to",
        "for",
        "on",
        "at",
        "by",
        "with",
        "from",
        "about",
        "into",
        "over",
        "under",
        "between",
        "through",
        "without",
        "during",
        "before",
        "after",
        "above",
        "below",
        "up",
        "down",
        "out",
        "off",
        "near",
        "against",
        "among",
        "within",
        "along",
        "behind",
        "beyond",
        "and",
        "or",
        "but",
        "so",
        "because",
        "if",
        "while",
        "when",
        "as",
        "than",
        "that",
        "though",
        "although",
        "nor",
        "yet",
        "until",
        "unless",
        "since",
        "not",
        "no",
        "yes",
        "be",
        "am",
        "is",
        "are",
        "was",
        "were",
        "been",
        "being",
        "have",
        "has",
        "had",
        "having",
        "do",
        "does",
        "did",
        "doing",
        "will",
        "would",
        "shall",
        "should",
        "can",
        "could",
        "may",
        "might",
        "must",
        "ought",
        "i",
        "you",
        "he",
        "she",
        "it",
        "we",
        "they",
        "me",
        "him",
        "her",
        "us",
        "them",
        "my",
        "your",
        "his",
        "its",
        "our",
        "their",
        "mine",
        "yours",
        "hers",
        "ours",
        "theirs",
        "myself",
        "yourself",
        "himself",
        "herself",
        "itself",
        "ourselves",
        "yourselves",
        "themselves",
        "this",
        "these",
        "those",
        "who",
        "whom",
        "whose",
        "which",
        "what",
        "whoever",
        "whatever",
        "one",
        "ones",
        "some",
        "any",
        "each",
        "every",
        "all",
        "both",
        "few",
        "many",
        "much",
        "several",
        "none",
        "other",
        "another",
        "such",
        "own",
        "same",
    }
)

META_MARKERS: tuple[str, ...] = (
    "to be continued",
    "продолжение следует",
    "as an ai",
    "i am an ai",
    "i'm an ai",
    "here is a story",
    "here's a story",
)

_WORD_RE = re.compile(r"[^\W\d_]+", re.UNICODE)
_NON_WORD_SPLIT_RE = re.compile(r"[^\w]+", re.UNICODE)


def _words(text: str, word_separated: bool) -> list[str]:
    if word_separated:
        return _WORD_RE.findall(text.lower())
    return [token for token in _NON_WORD_SPLIT_RE.split(text) if token]


def _normalize_lemma(word: str) -> str:
    if len(word) <= 3:
        return word
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    for suffix in ("ing", "ed", "er", "est", "ly"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)]
    if word.endswith("s") and not word.endswith("ss") and len(word) > 3:
        return word[:-1]
    return word


def _first_token(sentence: str, word_separated: bool) -> str:
    words = _words(sentence, word_separated)
    return words[0] if words else ""


def _target_word_present(text_lower: str, target: str, word_separated: bool) -> bool:
    lowered = target.lower().strip()
    if not lowered:
        return True
    if not word_separated:
        return lowered in text_lower
    if " " in lowered:
        return lowered in text_lower
    return re.search(rf"\b{re.escape(lowered)}\b", text_lower) is not None


def _volume(text: str, word_separated: bool) -> int:
    if word_separated:
        return len(_words(text, word_separated))
    return sum(1 for char in text if not char.isspace())


class StoryValidator:
    def validate(
        self,
        sentences: list[str],
        target_words: list[str],
        size: str,
        word_separated: bool,
        size_specs: dict[str, tuple[int, int, int, int]],
    ) -> ValidationResult:
        violations: list[Violation] = []
        violations.extend(self._check_coverage(sentences, target_words, word_separated))
        violations.extend(self._check_lemma_repeats(sentences, word_separated))
        violations.extend(self._check_sentence_starts(sentences, word_separated))
        violations.extend(self._check_completeness(sentences))
        violations.extend(self._check_size(sentences, size, word_separated, size_specs))
        return ValidationResult(violations=violations)

    @staticmethod
    def _check_coverage(sentences: list[str], target_words: list[str], word_separated: bool) -> list[Violation]:
        text_lower = " ".join(sentences).lower()
        missing = [word for word in target_words if not _target_word_present(text_lower, word, word_separated)]
        if not missing:
            return []
        return [
            Violation(
                type=ViolationType.MISSING_TARGET_WORD,
                description=f"Missing target words: {', '.join(missing)}",
                details=missing,
            )
        ]

    @staticmethod
    def _check_lemma_repeats(sentences: list[str], word_separated: bool) -> list[Violation]:
        counts: Counter[str] = Counter()
        for word in _words(" ".join(sentences), word_separated):
            if word in STOPWORDS:
                continue
            counts[_normalize_lemma(word)] += 1
        repeated = sorted(lemma for lemma, count in counts.items() if count > LEMMA_REPEAT_LIMIT)
        if not repeated:
            return []
        return [
            Violation(
                type=ViolationType.LEMMA_REPEAT,
                description=f"Repeated lemmas beyond limit of {LEMMA_REPEAT_LIMIT}: {', '.join(repeated)}",
                details=repeated,
            )
        ]

    @staticmethod
    def _check_sentence_starts(sentences: list[str], word_separated: bool) -> list[Violation]:
        repeated: list[str] = []
        previous = ""
        for sentence in sentences:
            token = _first_token(sentence, word_separated).lower()
            if token and token == previous:
                repeated.append(token)
            previous = token
        if not repeated:
            return []
        return [
            Violation(
                type=ViolationType.SENTENCE_START_REPEAT,
                description=f"Adjacent sentences start with the same word: {', '.join(repeated)}",
                details=repeated,
            )
        ]

    @staticmethod
    def _check_completeness(sentences: list[str]) -> list[Violation]:
        non_empty = [sentence.strip() for sentence in sentences if sentence.strip()]
        if not non_empty:
            return [Violation(type=ViolationType.INCOMPLETE, description="Story has no sentences", details=[])]
        lower = " ".join(non_empty).lower()
        for marker in META_MARKERS:
            if marker in lower:
                return [
                    Violation(
                        type=ViolationType.INCOMPLETE,
                        description=f"Meta-commentary or continuation marker found: '{marker}'",
                        details=[marker],
                    )
                ]
        last = non_empty[-1]
        if last.endswith(("...", "…")):
            return [
                Violation(
                    type=ViolationType.INCOMPLETE,
                    description="Story ends with an ellipsis instead of an explicit ending",
                    details=[],
                )
            ]
        if not re.search(r"[.!?][\"'”’»』]?$", last):
            return [
                Violation(
                    type=ViolationType.INCOMPLETE,
                    description="Story does not end with a proper sentence ending",
                    details=[],
                )
            ]
        return []

    @staticmethod
    def _check_size(
        sentences: list[str],
        size: str,
        word_separated: bool,
        size_specs: dict[str, tuple[int, int, int, int]],
    ) -> list[Violation]:
        spec = size_specs.get(size) or size_specs.get("medium")
        if spec is None:
            return []
        min_words, max_words, sentences_min, sentences_max = spec
        non_empty = [sentence for sentence in sentences if sentence.strip()]
        volume = _volume(" ".join(non_empty), word_separated)
        problems: list[str] = []
        if volume < min_words or volume > max_words:
            problems.append(f"volume {volume} outside {min_words}-{max_words}")
        if len(non_empty) < sentences_min or len(non_empty) > sentences_max:
            problems.append(f"sentence count {len(non_empty)} outside {sentences_min}-{sentences_max}")
        if not problems:
            return []
        return [
            Violation(
                type=ViolationType.SIZE_OUT_OF_RANGE,
                description="; ".join(problems),
                details=problems,
            )
        ]
