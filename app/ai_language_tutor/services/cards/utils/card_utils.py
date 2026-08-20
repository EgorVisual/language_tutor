from typing import Any

from ai_language_tutor.response_parser import TutorResponseParser


def extract_new_word_items(raw_text: str, parser: TutorResponseParser) -> list[dict[str, Any]]:
    parsed = parser.parse(raw_text)
    return parsed["new_words"]  # type: ignore[no-any-return]
