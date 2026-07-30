import re
from typing import Any


NEW_WORD_RE = re.compile(r"\*\*([^*]+?)\*\*\s*[—–\-]\s*([\s\S]*?)(?=\n\s*\*\*|\*\*|\Z)")


class TutorResponseParser:
    def parse(self, text: str) -> dict[str, Any]:
        parts = self._split(text)
        answer = parts[0].strip()
        meta = self._parse_meta(parts[1].strip() if len(parts) > 1 else "")

        new_words = self._extract_new_words(text)

        return {
            "answer": answer,
            "correction": meta.get("correction"),
            "why": meta.get("why"),
            "upgrade": meta.get("upgrade"),
            "new_words": new_words,
        }

    def _split(self, text: str) -> list[str]:
        return re.split(r"\n\s*---+\s*\n", text, maxsplit=1)

    def _parse_meta(self, section: str) -> dict[str, str | None]:
        if not section:
            return {}

        corr = self._extract_field(section, "Correction")
        why = self._extract_field(section, "Why")
        upgrade = self._extract_field(section, "Upgrade")

        return {
            "correction": corr,
            "why": why,
            "upgrade": upgrade,
        }

    def _extract_field(self, section: str, field_name: str) -> str | None:
        pattern = (
            rf"\*\*{re.escape(field_name)}:\*\*\s*"
            r"(.*?)(?:\n\s*\*\*(?:Correction|Why|Upgrade):\*\*|\Z)"
        )
        match = re.search(pattern, section, re.DOTALL)
        if match:
            return match.group(1).strip()
        return None

    def _extract_new_words(self, text: str) -> list[dict[str, str]]:
        words: list[dict[str, str]] = []
        seen: set[str] = set()
        for match in NEW_WORD_RE.finditer(text):
            word = match.group(1).strip()
            meaning = match.group(2).strip()
            if word.endswith(":"):
                continue
            if word.lower() not in seen:
                seen.add(word.lower())
                words.append({"word": word, "meaning": meaning})
        return words
