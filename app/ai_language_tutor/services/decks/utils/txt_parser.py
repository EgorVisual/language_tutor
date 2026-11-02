import re
from dataclasses import field, dataclass


@dataclass
class TxtCard:
    front: str
    back: str
    example: str | None = None
    transcription: str | None = None
    part_of_speech: str | None = None


@dataclass
class TxtHeader:
    separator: str = "\t"
    html: bool = False
    guid_column: int | None = None
    notetype_column: int | None = None
    tags_column: int | None = None


@dataclass
class TxtImportResult:
    cards: list[TxtCard] = field(default_factory=list)
    total_lines: int = 0
    parse_errors: list[str] = field(default_factory=list)


_IPA_CHARS = set("ˈˌːɪəæʃʤŋθðɒɔɜɑɹʌɛʊɡ")
_ACCENT_VOWELS = set("áéíóúýǽÁÉÍÓÚÝǼ")
_COMBINING_ACUTE = "\u0301"


def _is_ipa_field(text: str) -> bool:
    stripped = text.strip()
    if not stripped:
        return False
    bracketed = stripped.startswith("[") and stripped.endswith("]")
    if bracketed:
        inner = stripped[1:-1].strip()
    else:
        inner = stripped
    if not inner:
        return False
    if bracketed and " " not in inner and not any(ch.isdigit() for ch in inner):
        return True
    ipa_count = sum(1 for ch in inner if ch in _IPA_CHARS)
    has_accent = _COMBINING_ACUTE in inner or any(ch in inner for ch in _ACCENT_VOWELS)
    has_stress = "ˈ" in inner or "ˌ" in inner
    return ipa_count >= 2 or has_accent or has_stress


def _word_count(text: str) -> int:
    return len(text.split())


def _unescape_field(text: str) -> str:
    text = text.strip()
    if text.startswith('"') and text.endswith('"') and len(text) >= 2:
        text = text[1:-1].replace('""', '"')
    return text


def _clean_html(text: str) -> str:
    text = _unescape_field(text)
    text = text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    text = re.sub(r"<[^>]+>", "", text)
    return text.strip()


def _is_media_field(text: str) -> bool:
    stripped = text.strip()
    if not stripped:
        return True
    if stripped.startswith("[sound:"):
        return True
    if re.match(r"^<img\s", stripped, re.IGNORECASE):
        return True
    if re.search(r"<img\s", stripped, re.IGNORECASE):
        return True
    if re.search(r"\[sound:", stripped):
        return True
    return False


_POS_PREFIXES = ("n.", "v.", "adj.", "vt.", "vi.", "adv.", "prep.", "conj.", "pron.")


def _is_technical_id(text: str) -> bool:
    return bool(re.search(r"\d", text)) or "_" in text


def _is_word_candidate(text: str) -> bool:
    stripped = text.strip()
    if not stripped:
        return False
    if _is_media_field(stripped):
        return False
    if "[" in stripped or "]" in stripped:
        return False
    if "<" in stripped or ">" in stripped:
        return False
    if any(stripped.startswith(p) for p in _POS_PREFIXES):
        return False
    wc = _word_count(stripped)
    if not (1 <= wc <= 3):
        return False
    if _is_technical_id(stripped):
        return False
    return True


_POS_VOCAB = frozenset(
    {
        "noun",
        "verb",
        "adjective",
        "adverb",
        "preposition",
        "conjunction",
        "pronoun",
        "interjection",
        "article",
        "determiner",
        "numeral",
    }
)

_SECTION_MARKER_RE = re.compile(r"^\s*Word List\s+\d+\s*$", re.IGNORECASE)


def _is_pos_field(text: str) -> bool:
    return text.strip().lower() in _POS_VOCAB


def _is_section_marker(text: str) -> bool:
    return _SECTION_MARKER_RE.match(text) is not None


def _is_sentence_field(text: str) -> bool:
    stripped = text.strip()
    if _word_count(stripped) < 4:
        return False
    if not stripped[0].isupper():
        return False
    return stripped.endswith((".", "!", "?"))


class TxtParser:
    def __init__(self, file_content: bytes) -> None:
        self.file_content = file_content
        self.parse_errors: list[str] = []

    def parse(self) -> TxtImportResult:
        try:
            text = self.file_content.decode("utf-8")
        except UnicodeDecodeError:
            try:
                text = self.file_content.decode("latin-1")
            except Exception as e:  # noqa: BLE001
                raise ValueError(f"Cannot decode file: {e!s}")

        lines = text.splitlines()
        if not lines:
            return TxtImportResult(parse_errors=["Empty file"])

        header = self._parse_header(lines)
        data_lines = lines[self._header_line_count(lines) :]

        cards: list[TxtCard] = []
        skip_cols = set()
        for col in (header.guid_column, header.notetype_column, header.tags_column):
            if col is not None and 1 <= col <= 100:
                skip_cols.add(col - 1)

        for line_num, line in enumerate(data_lines, start=1):
            if not line.strip():
                continue
            try:
                fields = line.split(header.separator)
                card = self._classify_fields(fields, skip_cols)
                if card is not None:
                    cards.append(card)
            except Exception as e:  # noqa: BLE001
                self.parse_errors.append(f"Line {line_num}: {e!s}")

        return TxtImportResult(
            cards=cards,
            total_lines=len(data_lines),
            parse_errors=self.parse_errors,
        )

    def _header_line_count(self, lines: list[str]) -> int:
        count = 0
        for line in lines:
            if line.startswith("#"):
                count += 1
            else:
                break
        return count

    def _parse_header(self, lines: list[str]) -> TxtHeader:
        header = TxtHeader()
        for line in lines:
            if not line.startswith("#"):
                break
            if line.startswith("#separator:"):
                sep_value = line.split(":", 1)[1].strip().lower()
                if sep_value == "tab":
                    header.separator = "\t"
                elif sep_value == "comma":
                    header.separator = ","
                elif sep_value == "semicolon":
                    header.separator = ";"
                elif sep_value == "space":
                    header.separator = " "
                elif len(sep_value) == 1:
                    header.separator = sep_value
                else:
                    header.separator = sep_value
            elif line.startswith("#html:"):
                header.html = line.split(":", 1)[1].strip().lower() == "true"
            elif line.startswith("#guid column:"):
                try:
                    header.guid_column = int(line.split(":", 1)[1].strip())
                except ValueError:
                    pass
            elif line.startswith("#notetype column:"):
                try:
                    header.notetype_column = int(line.split(":", 1)[1].strip())
                except ValueError:
                    pass
            elif line.startswith("#tags column:"):
                try:
                    header.tags_column = int(line.split(":", 1)[1].strip())
                except ValueError:
                    pass
        return header

    def _classify_fields(self, fields: list[str], skip_cols: set[int]) -> TxtCard | None:
        selected: list[tuple[str, str]] = []
        for i, field_text in enumerate(fields):
            if i in skip_cols:
                continue
            raw_unescaped = _unescape_field(field_text)
            if _is_media_field(raw_unescaped):
                continue
            cleaned = _clean_html(field_text)
            if not cleaned:
                continue
            if _is_media_field(cleaned):
                continue
            if _is_section_marker(cleaned):
                continue
            selected.append((raw_unescaped, cleaned))

        if not selected:
            return None

        candidates = [c for _, c in selected]
        raws = [r for r, _ in selected]

        ipa_candidates: list[tuple[int, str]] = []
        for idx, c in enumerate(candidates):
            if _is_ipa_field(c):
                ipa_candidates.append((idx, c))

        word: str | None = None
        word_idx: int | None = None
        used_indices: set[int] = set()
        transcription_parts: list[str] = []

        if ipa_candidates:
            ipa_wc = _word_count(ipa_candidates[0][1])
            for idx, c in enumerate(candidates):
                if _is_word_candidate(c) and _word_count(c) == ipa_wc:
                    word = c
                    word_idx = idx
                    break
            if word is not None and word_idx is not None:
                used_indices.add(word_idx)
                for idx, c in ipa_candidates:
                    if _word_count(c) == _word_count(word):
                        transcription_parts.append(c)
                        used_indices.add(idx)

        if word is None:
            for idx, c in enumerate(candidates):
                if _is_word_candidate(c):
                    word = c
                    word_idx = idx
                    break
            if word is not None and word_idx is not None:
                used_indices.add(word_idx)
                for idx, c in ipa_candidates:
                    transcription_parts.append(c)
                    used_indices.add(idx)

        if word is None:
            return None

        transcription = " | ".join(transcription_parts) if transcription_parts else None

        part_of_speech: str | None = None
        for idx, c in enumerate(candidates):
            if idx in used_indices:
                continue
            if _is_pos_field(c):
                part_of_speech = c.strip().lower()
                used_indices.add(idx)
                break

        example: str | None = None
        ex_idx: int | None = None
        for idx, (raw, c) in enumerate(zip(raws, candidates)):
            if idx in used_indices:
                continue
            if "<b>" in raw.lower():
                example = c
                ex_idx = idx
                break

        if example is None:
            desc_idx: int | None = None
            for idx in range(len(candidates)):
                if idx not in used_indices:
                    desc_idx = idx
                    break
            if desc_idx is not None:
                for idx, c in enumerate(candidates):
                    if idx <= desc_idx or idx in used_indices:
                        continue
                    if _is_sentence_field(c):
                        example = c
                        ex_idx = idx
                        break

        if ex_idx is not None:
            used_indices.add(ex_idx)

        back_parts: list[str] = []
        for idx, c in enumerate(candidates):
            if idx in used_indices:
                continue
            if _is_technical_id(c):
                continue
            back_parts.append(c)

        back = "\n\n".join(back_parts) if back_parts else ""

        if not back:
            if transcription:
                back = transcription
            else:
                return None

        return TxtCard(
            front=word,
            back=back,
            transcription=transcription,
            example=example,
            part_of_speech=part_of_speech,
        )
