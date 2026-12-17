import io
import os
import re
from typing import Any
import sqlite3
import zipfile
import tempfile
from dataclasses import dataclass

import zstandard


MAX_DECOMPRESSED_SIZE = 250 * 1024 * 1024


@dataclass
class ApkgCard:
    front: str
    back: str
    example: str | None = None
    raw_fields: list[str] | None = None


@dataclass
class ApkgImportResult:
    cards: list[ApkgCard]
    total_notes: int
    parse_errors: list[str]


class APKGParser:
    def __init__(self, file_content: bytes) -> None:
        self.file_content = file_content
        self.parse_errors: list[str] = []

    def parse(self) -> ApkgImportResult:
        """Parse APKG file and extract cards with basic field mapping."""
        if not self.validate_file_size(self.file_content, 250):
            raise ValueError("APKG file exceeds maximum size limit (250MB)")

        try:
            with tempfile.NamedTemporaryFile(suffix=".apkg", delete=False) as tmp:
                tmp.write(self.file_content)
                tmp.flush()
                tmp_path = tmp.name

            try:
                with zipfile.ZipFile(tmp_path, "r") as z:
                    if "collection.anki21b" in z.namelist():
                        cards, total_notes = self._parse_anki21b(z)
                    elif "collection.anki2" not in z.namelist():
                        raise ValueError("Not a valid Anki APKG file: missing collection.anki2")
                    else:
                        cards, total_notes = self._parse_anki2(z)
            except zipfile.BadZipFile:
                raise ValueError("Invalid ZIP archive")
            except Exception as e:  # noqa: BLE001
                raise ValueError(f"Failed to parse APKG file: {e!s}")
            finally:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)
        except Exception as e:  # noqa: BLE001
            raise ValueError(f"File processing error: {e!s}")

        return ApkgImportResult(cards=cards, total_notes=total_notes, parse_errors=self.parse_errors)

    def _parse_anki2(self, z: zipfile.ZipFile) -> tuple[list[ApkgCard], int]:
        """Parse legacy collection.anki2 SQLite database."""
        with z.open("collection.anki2") as f:
            db_data = f.read()

        with tempfile.NamedTemporaryFile(suffix=".anki2", delete=False) as db_tmp:
            db_tmp.write(db_data)
            db_tmp.flush()
            db_path = db_tmp.name

        try:
            conn = sqlite3.connect(db_path)
            try:
                cursor = conn.cursor()

                cursor.execute("SELECT COUNT(*) FROM notes")
                total_notes: int = cursor.fetchone()[0]

                if total_notes == 0:
                    self.parse_errors.append("No notes found in APKG file")
                    return [], 0

                # Check for Anki update message files
                if total_notes == 1:
                    cursor.execute("SELECT flds FROM notes LIMIT 1")
                    sample_note = cursor.fetchone()
                    if sample_note and sample_note[0]:
                        first_field = sample_note[0].split("\x1f")[0] if "\x1f" in sample_note[0] else sample_note[0]
                        if "Please update to the latest Anki version" in first_field:
                            raise ValueError(
                                "APKG file requires Anki update. "
                                "Please update Anki to latest version and re-export the file."
                            )

                return self._map_notes(cursor), total_notes
            finally:
                conn.close()
        except sqlite3.Error as e:
            raise ValueError(f"Database error: {e!s}")
        finally:
            if os.path.exists(db_path):
                os.unlink(db_path)

    def _parse_anki21b(self, z: zipfile.ZipFile) -> tuple[list[ApkgCard], int]:
        """Parse zstd-compressed collection.anki21b SQLite database (Anki 2.1.50+)."""
        with z.open("collection.anki21b") as f:
            compressed = f.read()

        db_data = self._decompress_zstd(compressed)

        with tempfile.NamedTemporaryFile(suffix=".anki21b", delete=False) as db_tmp:
            db_tmp.write(db_data)
            db_tmp.flush()
            db_path = db_tmp.name

        try:
            conn = sqlite3.connect(db_path)
            try:
                cursor = conn.cursor()

                cursor.execute("SELECT COUNT(*) FROM notes")
                total_notes: int = cursor.fetchone()[0]

                if total_notes == 0:
                    self.parse_errors.append("No notes found in APKG file")
                    return [], 0

                return self._map_notes(cursor), total_notes
            finally:
                conn.close()
        except sqlite3.Error as e:
            raise ValueError(f"Database error: {e!s}")
        finally:
            if os.path.exists(db_path):
                os.unlink(db_path)

    def _map_notes(self, cursor: sqlite3.Cursor) -> list[ApkgCard]:
        """Map note rows to ApkgCard using the existing positional field mapping."""
        cards: list[ApkgCard] = []
        cursor.execute("SELECT flds FROM notes")
        notes = cursor.fetchall()

        for i, (flds,) in enumerate(notes):
            try:
                if not flds or not isinstance(flds, str):
                    self.parse_errors.append(f"Note {i + 1}: invalid field data")
                    continue

                card = self._parse_note_fields(flds, i)
                if card:
                    # Additional validation
                    if not card.front or not card.back:
                        self.parse_errors.append(f"Note {i + 1}: empty front/back after parsing")
                    elif len(card.front) > 500 or len(card.back) > 2000:
                        self.parse_errors.append(f"Note {i + 1}: field too long")
                    else:
                        cards.append(card)
            except Exception as e:  # noqa: BLE001
                self.parse_errors.append(f"Note {i + 1}: unexpected error - {e!s}")

        return cards

    def _decompress_zstd(self, data: bytes) -> bytes:
        """Decompress zstd data with an upper bound on the decompressed size."""
        try:
            return zstandard.ZstdDecompressor().decompress(data, max_output_size=MAX_DECOMPRESSED_SIZE)
        except zstandard.ZstdError as e:
            raise ValueError(f"Failed to decompress collection.anki21b: {e!s}")

    def _parse_note_fields(self, flds: str, note_index: int) -> ApkgCard | None:
        """Parse note fields and map to Card model for TOEFL format."""
        fields = flds.split("\x1f")

        try:
            # Try different field mapping strategies
            card = self._try_toefl_mapping(fields, note_index)
            if card:
                return card

            # Fallback to basic mapping
            card = self._try_basic_mapping(fields, note_index)
            if card:
                return card

            self.parse_errors.append(f"Note {note_index + 1}: could not map any fields")
            return None
        except Exception as e:  # noqa: BLE001
            self.parse_errors.append(f"Note {note_index + 1}: failed to parse fields - {e!s}")
            return None

    def _try_toefl_mapping(self, fields: list[str], note_index: int) -> ApkgCard | None:
        """Try TOEFL-specific field mapping."""
        if len(fields) < 15:  # TOEFL format typically has 15+ fields
            return None

        word = fields[0].strip() if len(fields) > 0 and fields[0].strip() else None
        definition = fields[3].strip() if len(fields) > 3 and fields[3].strip() else None
        example_en = fields[4].strip() if len(fields) > 4 and fields[4].strip() else None

        if not word or not definition:
            return None

        return self._create_card(word, definition, example_en, fields)

    def _try_basic_mapping(self, fields: list[str], note_index: int) -> ApkgCard | None:
        """Try basic field mapping for simpler formats."""
        front: str | None = None
        back: str | None = None
        example: str | None = None

        for field in fields:
            if field:
                if front is None:
                    front = field
                elif back is None:
                    back = field
                elif example is None:
                    example = field

        if front and back:
            return self._create_card(front, back, example, fields)

        return None

    def _create_card(self, front: str, back: str, example: str | None, raw_fields: list[str]) -> ApkgCard:
        """Create ApkgCard with cleaned fields."""
        front = self._clean_html(front)
        back = self._clean_html(back)
        example = self._clean_html(example) if example else None

        return ApkgCard(
            front=front,
            back=back,
            example=example,
            raw_fields=raw_fields if len(raw_fields) > 10 else None,  # Save for debugging
        )

    def _clean_html(self, text: str) -> str:
        """Basic HTML cleaning - remove simple tags."""
        text = re.sub(r"<[^>]+>", "", text)
        text = text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
        return text.strip()

    @staticmethod
    def validate_file_size(file_content: bytes, max_size_mb: int) -> bool:
        """Validate APKG file size."""
        max_size_bytes = max_size_mb * 1024 * 1024
        return len(file_content) <= max_size_bytes

    @staticmethod
    def get_apkg_info(file_content: bytes) -> dict[str, Any]:
        """Get basic info about APKG file without full parsing."""
        try:
            with zipfile.ZipFile(io.BytesIO(file_content)) as z:
                file_list = z.namelist()
                has_anki21b = "collection.anki21b" in file_list
                has_anki2 = "collection.anki2" in file_list
                has_media = "media" in file_list
                collection_name = "collection.anki21b" if has_anki21b else ("collection.anki2" if has_anki2 else "")

                return {
                    "is_valid": has_anki21b or has_anki2,
                    "has_media": has_media,
                    "has_anki21b": has_anki21b,
                    "file_count": len(file_list),
                    "collection_size": z.getinfo(collection_name).file_size if collection_name else 0,
                }
        except zipfile.BadZipFile:
            return {"is_valid": False, "error": "Not a valid ZIP file"}
