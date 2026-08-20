from typing import Any

from ai_language_tutor.response_parser import TutorResponseParser


_parser = TutorResponseParser()


def truncate_title(text: str, max_length: int = 60) -> str:
    return text[:max_length].strip()


def parse_assistant_response(raw_text: str) -> dict[str, Any]:
    return _parser.parse(raw_text)  # type: ignore[no-any-return]
