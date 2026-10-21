import re
import json
from dataclasses import field, dataclass


DECK_FILE_FORMAT = "language-tutor-deck"
SUPPORTED_VERSION = 1
DECK_FILE_EXTENSION = ".deck.json"

REQUIRED_FIELDS = ("front", "back")
DEFAULT_CONTENT_FIELDS = ("example", "transcription", "part_of_speech", "translation")
OPTIONAL_FIELDS = ("example", "transcription", "part_of_speech", "translation", "difficulty")
SUPPORTED_FIELDS = REQUIRED_FIELDS + OPTIONAL_FIELDS
TEXT_FIELDS = ("example", "transcription", "part_of_speech", "translation")

MAX_CARDS = 100_000
MAX_FRONT_LENGTH = 500
MAX_BACK_LENGTH = 2000
MAX_TEXT_FIELD_LENGTH = 2000
MIN_DIFFICULTY = 1
MAX_DIFFICULTY = 10

UNSAFE_FILENAME_CHARS = re.compile(r'[\\/:*?"<>|\x00-\x1f]')


@dataclass
class DeckFileCard:
    front: str
    back: str
    example: str | None = None
    transcription: str | None = None
    part_of_speech: str | None = None
    translation: str | None = None
    difficulty: int | None = None


@dataclass
class DeckFileImportResult:
    cards: list[DeckFileCard]
    total: int
    parse_errors: list[str] = field(default_factory=list)


class DeckFileParser:
    def __init__(self, file_content: bytes) -> None:
        self.file_content = file_content
        self.parse_errors: list[str] = []

    def parse(self) -> DeckFileImportResult:
        """Parse native deck file and extract cards. Raises ValueError on fatal errors."""
        data = self._decode()

        if not isinstance(data, dict):
            raise ValueError("Invalid deck file: root must be a JSON object")

        if data.get("format") != DECK_FILE_FORMAT:
            raise ValueError("Invalid deck file: unknown format")

        version = data.get("version")
        if version != SUPPORTED_VERSION:
            raise ValueError(f"Unsupported deck file version: {version!r}")

        raw_cards = data.get("cards")
        if not isinstance(raw_cards, list):
            raise ValueError("Invalid deck file: 'cards' must be a list")
        if len(raw_cards) > MAX_CARDS:
            raise ValueError(f"Deck file contains too many cards (limit {MAX_CARDS})")

        cards: list[DeckFileCard] = []
        for index, raw_card in enumerate(raw_cards):
            card = self._parse_card(raw_card, index)
            if card is not None:
                cards.append(card)

        return DeckFileImportResult(cards=cards, total=len(raw_cards), parse_errors=self.parse_errors)

    def _decode(self) -> object:
        try:
            return json.loads(self.file_content.decode("utf-8-sig"))
        except UnicodeDecodeError:
            raise ValueError("Invalid deck file: not valid UTF-8")
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid deck file: {e.msg}")

    def _parse_card(self, raw_card: object, index: int) -> DeckFileCard | None:
        label = f"Card {index + 1}"
        if not isinstance(raw_card, dict):
            self.parse_errors.append(f"{label}: is not an object")
            return None

        front = self._required_text(raw_card, "front", MAX_FRONT_LENGTH, label)
        if front is None:
            return None
        back = self._required_text(raw_card, "back", MAX_BACK_LENGTH, label)
        if back is None:
            return None

        optional: dict[str, str | None] = {}
        for name in TEXT_FIELDS:
            value = raw_card.get(name)
            if value is None:
                optional[name] = None
                continue
            if not isinstance(value, str):
                self.parse_errors.append(f"{label}: field '{name}' must be a string")
                return None
            if len(value) > MAX_TEXT_FIELD_LENGTH:
                self.parse_errors.append(f"{label}: field '{name}' too long")
                return None
            stripped = value.strip()
            optional[name] = stripped or None

        difficulty = self._parse_difficulty(raw_card.get("difficulty"), label)
        if difficulty is False:
            return None

        return DeckFileCard(
            front=front,
            back=back,
            example=optional["example"],
            transcription=optional["transcription"],
            part_of_speech=optional["part_of_speech"],
            translation=optional["translation"],
            difficulty=difficulty,
        )

    def _required_text(self, raw_card: dict[str, object], name: str, max_length: int, label: str) -> str | None:
        value = raw_card.get(name)
        if not isinstance(value, str) or not value.strip():
            self.parse_errors.append(f"{label}: missing required field '{name}'")
            return None
        stripped = value.strip()
        if len(stripped) > max_length:
            self.parse_errors.append(f"{label}: field '{name}' too long")
            return None
        return stripped

    def _parse_difficulty(self, value: object, label: str) -> int | None | bool:
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, int):
            self.parse_errors.append(f"{label}: field 'difficulty' must be an integer")
            return False
        if value < MIN_DIFFICULTY or value > MAX_DIFFICULTY:
            self.parse_errors.append(f"{label}: field 'difficulty' out of range")
            return False
        return value


def build_deck_filename(deck_name: str) -> str:
    safe_name = UNSAFE_FILENAME_CHARS.sub("_", (deck_name or "").strip()).strip(" .")
    return f"{safe_name or 'deck'}{DECK_FILE_EXTENSION}"
