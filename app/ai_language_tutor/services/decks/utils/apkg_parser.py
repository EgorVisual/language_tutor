import sqlite3
import zipfile
import tempfile
from dataclasses import dataclass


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
    def __init__(self, file_content: bytes):
        self.file_content = file_content
        self.parse_errors: list[str] = []

    def parse(self) -> ApkgImportResult:
        """Parse APKG file and extract cards with basic field mapping."""
        cards: list[ApkgCard] = []
        total_notes = 0

        # Validate file size first
        if not self.validate_file_size(self.file_content, 250):
            raise ValueError("APKG file exceeds maximum size limit (250MB)")

        try:
            with tempfile.NamedTemporaryFile(suffix=".apkg", delete=False) as tmp:
                tmp.write(self.file_content)
                tmp.flush()
                tmp_path = tmp.name

            try:
                with zipfile.ZipFile(tmp_path, "r") as z:
                    if "collection.anki2" not in z.namelist():
                        raise ValueError("Not a valid Anki APKG file: missing collection.anki2")

                    with z.open("collection.anki2") as f:
                        db_data = f.read()

                    with tempfile.NamedTemporaryFile(suffix=".anki2", delete=False) as db_tmp:
                        db_tmp.write(db_data)
                        db_tmp.flush()
                        db_path = db_tmp.name

                    try:
                        conn = sqlite3.connect(db_path)
                        cursor = conn.cursor()

                        cursor.execute("SELECT COUNT(*) FROM notes")
                        total_notes = cursor.fetchone()[0]

                        if total_notes == 0:
                            self.parse_errors.append("No notes found in APKG file")
                            return ApkgImportResult(
                                cards=cards,
                                total_notes=0,
                                parse_errors=self.parse_errors
                            )
                        
                        # Check for Anki update message files
                        if total_notes == 1:
                            cursor.execute("SELECT flds FROM notes LIMIT 1")
                            sample_note = cursor.fetchone()
                            if sample_note and sample_note[0]:
                                first_field = sample_note[0].split('\x1f')[0] if '\x1f' in sample_note[0] else sample_note[0]
                                if "Please update to the latest Anki version" in first_field:
                                    raise ValueError(
                                        "APKG file requires Anki update. "
                                        "Please update Anki to latest version and re-export the file."
                                    )

                        cursor.execute("SELECT flds FROM notes")
                        notes = cursor.fetchall()

                        for i, (flds,) in enumerate(notes):
                            try:
                                if not flds or not isinstance(flds, str):
                                    self.parse_errors.append(f"Note {i+1}: invalid field data")
                                    continue
                                    
                                card = self._parse_note_fields(flds, i)
                                if card:
                                    # Additional validation
                                    if not card.front or not card.back:
                                        self.parse_errors.append(f"Note {i+1}: empty front/back after parsing")
                                    elif len(card.front) > 500 or len(card.back) > 2000:
                                        self.parse_errors.append(f"Note {i+1}: field too long")
                                    else:
                                        cards.append(card)
                            except Exception as e:
                                self.parse_errors.append(f"Note {i+1}: unexpected error - {e!s}")

                        conn.close()
                    except sqlite3.Error as e:
                        raise ValueError(f"Database error: {e!s}")
                    finally:
                        import os
                        if os.path.exists(db_path):
                            os.unlink(db_path)
            except zipfile.BadZipFile:
                raise ValueError("Invalid ZIP archive")
            except Exception as e:
                raise ValueError(f"Failed to parse APKG file: {e!s}")
            finally:
                import os
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)
        except Exception as e:
            raise ValueError(f"File processing error: {e!s}")

        return ApkgImportResult(
            cards=cards,
            total_notes=total_notes,
            parse_errors=self.parse_errors
        )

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
                
            self.parse_errors.append(f"Note {note_index+1}: could not map any fields")
            return None
        except Exception as e:
            self.parse_errors.append(f"Note {note_index+1}: failed to parse fields - {e!s}")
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
        front = None
        back = None
        example = None

        for i, field in enumerate(fields):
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
            raw_fields=raw_fields if len(raw_fields) > 10 else None  # Save for debugging
        )

    def _clean_html(self, text: str) -> str:
        """Basic HTML cleaning - remove simple tags."""
        # Replace common HTML entities
        text = text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
        
        # Remove simple HTML tags (non-nested)
        import re
        text = re.sub(r"<[^>]+>", "", text)
        
        return text.strip()

    @staticmethod
    def validate_file_size(file_content: bytes, max_size_mb: int) -> bool:
        """Validate APKG file size."""
        max_size_bytes = max_size_mb * 1024 * 1024
        return len(file_content) <= max_size_bytes

    @staticmethod
    def get_apkg_info(file_content: bytes) -> dict[str, any]:
        """Get basic info about APKG file without full parsing."""
        try:
            with zipfile.ZipFile(tempfile.NamedTemporaryFile(suffix=".apkg")) as tmp:
                tmp.write(file_content)
                tmp.flush()

                with zipfile.ZipFile(tmp.name, "r") as z:
                    file_list = z.namelist()
                    has_collection = "collection.anki2" in file_list
                    has_media = "media" in file_list
                    
                    return {
                        "is_valid": has_collection,
                        "has_media": has_media,
                        "file_count": len(file_list),
                        "collection_size": z.getinfo("collection.anki2").file_size if has_collection else 0
                    }
        except:
            return {"is_valid": False, "error": "Not a valid ZIP file"}