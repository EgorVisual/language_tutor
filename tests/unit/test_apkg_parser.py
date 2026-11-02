import os
import sqlite3
import zipfile
import tempfile

import pytest

from app.ai_language_tutor.services.decks.utils.apkg_parser import APKGParser


class TestAPKGParser:
    def test_validate_file_size(self) -> None:
        """Test file size validation."""
        small_content = b"x" * 100
        large_content = b"x" * (251 * 1024 * 1024)  # 251MB

        assert APKGParser.validate_file_size(small_content, max_size_mb=200)
        assert not APKGParser.validate_file_size(large_content, max_size_mb=250)
        assert APKGParser.validate_file_size(small_content, max_size_mb=1)

    def test_clean_html(self) -> None:
        """Test HTML cleaning."""
        parser = APKGParser(b"test")

        # Test HTML entities
        assert parser._clean_html("test&amp;test") == "test&test"
        assert parser._clean_html("test&lt;test&gt;") == "test<test>"
        assert parser._clean_html("test&nbsp;test") == "test test"

        # Test HTML tags
        assert parser._clean_html("test<br>test") == "testtest"
        assert parser._clean_html("test<div>test</div>") == "testtest"
        assert parser._clean_html("test<span>test</span>") == "testtest"

    def test_try_toefl_mapping(self) -> None:
        """Test TOEFL field mapping."""
        parser = APKGParser(b"test")

        # Valid TOEFL fields
        fields = ["word", "", "", "definition", "example sentence", ""] + [""] * 10
        card = parser._try_toefl_mapping(fields, 0)
        assert card is not None
        assert card.front == "word"
        assert card.back == "definition"
        assert card.example == "example sentence"

        # Invalid (not enough fields)
        fields = ["word", "definition"]
        card = parser._try_toefl_mapping(fields, 124)
        assert card is None

        # Missing required fields
        fields = ["", "", "", "", ""] + [""] * 10
        card = parser._try_toefl_mapping(fields, 0)
        assert card is None

    def test_try_basic_mapping(self) -> None:
        """Test basic field mapping."""
        parser = APKGParser(b"test")

        # Valid basic fields
        fields = ["front word", "back definition with multiple words"]
        card = parser._try_basic_mapping(fields, 0)
        assert card is not None
        assert card.front == "front word"
        assert card.back == "back definition with multiple words"

        # With example
        fields = ["front", "back definition", "example sentence with dot."]
        card = parser._try_basic_mapping(fields, 0)
        assert card is not None
        assert card.front == "front"
        assert card.back == "back definition"
        assert card.example == "example sentence with dot."

        # Empty fields are skipped
        fields = ["front", "", "example"]
        card = parser._try_basic_mapping(fields, 0)
        assert card is not None
        assert card.front == "front"
        assert card.back == "example"

    def test_create_card(self) -> None:
        """Test card creation with HTML cleaning."""
        parser = APKGParser(b"test")

        fields = ["field1", "field2", "field3"]
        card = parser._create_card("<b>word</b>", "<i>definition</i>&amp;test", "<span>example</span>", fields)

        assert card.front == "word"
        assert card.back == "definition&test"
        assert card.example == "example"
        assert card.raw_fields is None

    def test_parse_note_fields(self) -> None:
        """Test note field parsing with different strategies."""
        parser = APKGParser(b"test")

        # TOEFL format
        toefl_fields = ["word", "", "", "definition", "example"] + [""] * 11
        flds = "\x1f".join(toefl_fields)
        card = parser._parse_note_fields(flds, 0)
        assert card is not None
        assert card.front == "word"
        assert card.back == "definition"
        assert card.example == "example"

        # Basic format
        basic_fields = ["front", "back definition", "example."]
        flds = "\x1f".join(basic_fields)
        card = parser._parse_note_fields(flds, 1)
        assert card is not None
        assert card.front == "front"
        assert card.back == "back definition"

        # Invalid (empty fields)
        invalid_fields = ["", "", ""]
        flds = "\x1f".join(invalid_fields)
        card = parser._parse_note_fields(flds, 2)
        assert card is None
        assert len(parser.parse_errors) > 0

    def test_parse_invalid_file(self) -> None:
        """Test parsing invalid files."""
        # Invalid ZIP
        with pytest.raises(ValueError, match="Invalid ZIP archive"):
            APKGParser(b"not a zip file").parse()

        # File too large
        large_content = b"x" * (251 * 1024 * 1024)
        parser = APKGParser(large_content)
        with pytest.raises(ValueError, match="exceeds maximum size"):
            parser.parse()

    def test_parse_with_real_data(self) -> None:
        """Test parsing with real APKG data."""
        with tempfile.NamedTemporaryFile(suffix=".apkg", delete=False) as tmp:
            with zipfile.ZipFile(tmp, "w") as z:
                with tempfile.NamedTemporaryFile(suffix=".anki2", delete=False) as db_tmp:
                    conn = sqlite3.connect(db_tmp.name)
                    cursor = conn.cursor()
                    cursor.execute("CREATE TABLE notes (id INTEGER PRIMARY KEY, flds TEXT)")
                    cursor.execute("INSERT INTO notes (flds) VALUES (?)", ("word\x1f\x1f\x1fdefinition\x1fexample",))
                    cursor.execute("INSERT INTO notes (flds) VALUES (?)", ("front\x1fback\x1f\x1f\x1f",))
                    conn.commit()
                    conn.close()

                    z.write(db_tmp.name, "collection.anki2")
                    os.unlink(db_tmp.name)

            tmp.flush()
            with open(tmp.name, "rb") as f:
                content = f.read()

        parser = APKGParser(content)
        result = parser.parse()

        assert result.total_notes == 2
        assert len(result.cards) == 2
        assert result.cards[0].front == "word"
        assert result.cards[0].back == "definition"
        assert result.cards[0].example == "example"

        os.unlink(tmp.name)

    def test_get_apkg_info(self) -> None:
        """Test getting APKG file info."""
        # Create a test APKG file
        with tempfile.NamedTemporaryFile(suffix=".apkg", delete=False) as tmp:
            with zipfile.ZipFile(tmp, "w") as z:
                # Create collection.anki2
                with tempfile.NamedTemporaryFile(suffix=".anki2", delete=False) as db_tmp:
                    conn = sqlite3.connect(db_tmp.name)
                    cursor = conn.cursor()
                    cursor.execute("CREATE TABLE notes (id INTEGER PRIMARY KEY, flds TEXT)")
                    cursor.execute("INSERT INTO notes (flds) VALUES ('test')")
                    conn.commit()
                    conn.close()

                    z.write(db_tmp.name, "collection.anki2")
                    os.unlink(db_tmp.name)

                # Create media file
                z.writestr("media", '{"1": "sound.mp3"}')

            tmp.flush()
            with open(tmp.name, "rb") as f:
                content = f.read()

        info = APKGParser.get_apkg_info(content)

        assert info["is_valid"]
        assert info["has_media"]
        assert info["file_count"] == 2
        assert info["collection_size"] > 0

        # Cleanup
        os.unlink(tmp.name)

    def test_parse_empty_apkg(self) -> None:
        """Test parsing empty APKG file."""
        # Create empty APKG
        with tempfile.NamedTemporaryFile(suffix=".apkg", delete=False) as tmp:
            with zipfile.ZipFile(tmp, "w") as z:
                # Create empty collection
                with tempfile.NamedTemporaryFile(suffix=".anki2", delete=False) as db_tmp:
                    conn = sqlite3.connect(db_tmp.name)
                    cursor = conn.cursor()
                    cursor.execute("CREATE TABLE notes (id INTEGER PRIMARY KEY, flds TEXT)")
                    conn.commit()
                    conn.close()

                    z.write(db_tmp.name, "collection.anki2")
                    os.unlink(db_tmp.name)

            tmp.flush()
            with open(tmp.name, "rb") as f:
                content = f.read()

        parser = APKGParser(content)
        result = parser.parse()

        assert result.total_notes == 0
        assert len(result.cards) == 0
        assert len(result.parse_errors) > 0  # Should have error about no notes

        # Cleanup
        os.unlink(tmp.name)
