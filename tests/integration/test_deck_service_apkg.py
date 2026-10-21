import os
import sqlite3
import zipfile
import tempfile
from unittest.mock import Mock, patch

import pytest
from ai_language_tutor.domain.models.deck import Deck
from ai_language_tutor.services.cards.service import CardService, CardAlreadyExistsError
from ai_language_tutor.services.decks.service import DeckService
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository


class TestDeckServiceAPKGImport:
    def test_import_apkg_success(self):
        """Test successful APKG import."""
        # Mock dependencies
        mock_deck_repo = Mock(spec=DeckRepository)
        mock_card_service = Mock(spec=CardService)
        
        # Mock deck exists
        mock_deck = Mock(spec=Deck)
        mock_deck.id = 1
        mock_deck.name = "Test Deck"
        mock_deck_repo.get_by_id.return_value = mock_deck
        
        # Mock card creation
        mock_card_service.create_card.return_value = {"id": 1, "front": "test"}
        
        # Create test APKG content
        apkg_content = self._create_test_apkg(["word1", "word2"], ["def1", "def2"])
        
        # Create service and import
        service = DeckService(mock_deck_repo)
        result = service.import_apkg(1, "u1", apkg_content, mock_card_service)
        
        # Verify results
        assert result["deck_id"] == 1
        assert result["deck_name"] == "Test Deck"
        assert result["imported"] == 2
        assert result["failed"] == 0
        assert result["total_attempted"] == 2
        assert "errors" in result
        assert "processing_time_seconds" in result
        
        # Verify card service was called correctly
        assert mock_card_service.create_card.call_count == 2
        mock_card_service.create_card.assert_any_call(
            front="word1",
            back="def1",
            deck_id=1,
            example="Example for word1",
            user_id="u1",
            support_language="ru",
        )
        mock_card_service.create_card.assert_any_call(
            front="word2",
            back="def2",
            deck_id=1,
            example="Example for word2",
            user_id="u1",
            support_language="ru",
        )

    def test_import_apkg_with_duplicates(self):
        """Test APKG import with duplicate cards."""
        mock_deck_repo = Mock(spec=DeckRepository)
        mock_card_service = Mock(spec=CardService)
        
        mock_deck = Mock(spec=Deck)
        mock_deck.id = 1
        mock_deck.name = "Test Deck"
        mock_deck_repo.get_by_id.return_value = mock_deck
        
        # First card succeeds, second is duplicate
        mock_card_service.create_card.side_effect = [
            {"id": 1},
            CardAlreadyExistsError("duplicate"),
            {"id": 3}
        ]
        
        apkg_content = self._create_test_apkg(
            ["word1", "word2", "word3"],
            ["def1", "def2", "def3"]
        )
        
        service = DeckService(mock_deck_repo)
        result = service.import_apkg(1, "u1", apkg_content, mock_card_service)
        
        assert result["imported"] == 2  # word1 and word3
        assert result["duplicate_skipped"] == 1  # word2
        assert result["failed"] == 0

    def test_import_apkg_with_errors(self):
        """Test APKG import with some failing cards."""
        mock_deck_repo = Mock(spec=DeckRepository)
        mock_card_service = Mock(spec=CardService)
        
        mock_deck = Mock(spec=Deck)
        mock_deck.id = 1
        mock_deck.name = "Test Deck"
        mock_deck_repo.get_by_id.return_value = mock_deck
        
        # Mix of success and failure
        mock_card_service.create_card.side_effect = [
            {"id": 1},
            ValueError("Invalid data"),
            {"id": 3},
            RuntimeError("Database error")
        ]
        
        apkg_content = self._create_test_apkg(
            ["good1", "bad1", "good2", "bad2"],
            ["def1", "def2", "def3", "def4"]
        )
        
        service = DeckService(mock_deck_repo)
        result = service.import_apkg(1, "u1", apkg_content, mock_card_service)
        
        assert result["imported"] == 2
        assert result["failed"] == 2
        assert result["error_count"] >= 2  # At least 2 card errors
        assert len(result["errors"]) <= 20  # Limited error list

    def test_import_apkg_deck_not_found(self):
        """Test APKG import when deck doesn't exist."""
        mock_deck_repo = Mock(spec=DeckRepository)
        mock_card_service = Mock(spec=CardService)
        
        mock_deck_repo.get_by_id.return_value = None
        
        service = DeckService(mock_deck_repo)
        apkg_content = self._create_test_apkg(["word"], ["def"])
        
        with pytest.raises(ValueError, match="Deck with id 999 does not exist"):
            service.import_apkg(999, "u1", apkg_content, mock_card_service)

    def test_import_apkg_file_too_large(self):
        """Test APKG import with file exceeding size limit."""
        mock_deck_repo = Mock(spec=DeckRepository)
        mock_card_service = Mock(spec=CardService)
        
        mock_deck = Mock(spec=Deck)
        mock_deck.id = 1
        mock_deck.name = "Test Deck"
        mock_deck_repo.get_by_id.return_value = mock_deck
        
        # Create file larger than limit (201MB)
        large_content = b"x" * (251 * 1024 * 1024)
        
        service = DeckService(mock_deck_repo)
        
        with pytest.raises(ValueError, match="exceeds maximum size limit"):
            service.import_apkg(1, "u1", large_content, mock_card_service, max_file_size_mb=200)

    def test_import_apkg_invalid_zip(self):
        """Test APKG import with invalid ZIP file."""
        mock_deck_repo = Mock(spec=DeckRepository)
        mock_card_service = Mock(spec=CardService)
        
        mock_deck = Mock(spec=Deck)
        mock_deck.id = 1
        mock_deck.name = "Test Deck"
        mock_deck_repo.get_by_id.return_value = mock_deck
        
        service = DeckService(mock_deck_repo)
        invalid_content = b"not a zip file"
        
        with pytest.raises(ValueError, match="not a valid ZIP archive"):
            service.import_apkg(1, "u1", invalid_content, mock_card_service)

    def test_import_apkg_empty_file(self):
        """Test APKG import with empty or invalid APKG file."""
        mock_deck_repo = Mock(spec=DeckRepository)
        mock_card_service = Mock(spec=CardService)
        
        mock_deck = Mock(spec=Deck)
        mock_deck.id = 1
        mock_deck.name = "Test Deck"
        mock_deck_repo.get_by_id.return_value = mock_deck
        
        # Create empty ZIP (valid ZIP but no collection.anki2)
        with tempfile.NamedTemporaryFile(suffix=".apkg", delete=False) as tmp:
            with zipfile.ZipFile(tmp, "w") as z:
                z.writestr("empty.txt", "")
            tmp.flush()
            with open(tmp.name, "rb") as f:
                empty_content = f.read()
            os.unlink(tmp.name)
        
        service = DeckService(mock_deck_repo)
        
        with pytest.raises(ValueError, match="Not a valid Anki APKG file"):
            service.import_apkg(1, "u1", empty_content, mock_card_service)

    def test_import_apkg_performance_stats(self):
        """Test that performance statistics are included in results."""
        mock_deck_repo = Mock(spec=DeckRepository)
        mock_card_service = Mock(spec=CardService)
        
        mock_deck = Mock(spec=Deck)
        mock_deck.id = 1
        mock_deck.name = "Test Deck"
        mock_deck_repo.get_by_id.return_value = mock_deck
        
        # Create 10 cards
        words = [f"word{i}" for i in range(10)]
        defs = [f"definition{i}" for i in range(10)]
        apkg_content = self._create_test_apkg(words, defs)
        
        mock_card_service.create_card.return_value = {"id": 1}
        
        service = DeckService(mock_deck_repo)
        result = service.import_apkg(1, "u1", apkg_content, mock_card_service)
        
        assert "processing_time_seconds" in result
        assert isinstance(result["processing_time_seconds"], float)
        assert result["processing_time_seconds"] >= 0
        
        assert "cards_per_second" in result
        assert isinstance(result["cards_per_second"], float)
        
        assert "success_rate" in result
        assert 0 <= result["success_rate"] <= 100

    def _create_test_apkg(self, words: list[str], definitions: list[str]) -> bytes:
        """Create a test APKG file with given words and definitions."""
        if len(words) != len(definitions):
            raise ValueError("Words and definitions must have same length")
        
        # Create temporary SQLite database
        with tempfile.NamedTemporaryFile(suffix=".anki2", delete=False) as db_tmp:
            conn = sqlite3.connect(db_tmp.name)
            cursor = conn.cursor()
            
            # Create notes table (simplified Anki structure)
            cursor.execute("""
                CREATE TABLE notes (
                    id INTEGER PRIMARY KEY,
                    flds TEXT
                )
            """)
            
            # Insert test notes
            for i, (word, definition) in enumerate(zip(words, definitions)):
                # TOEFL format: word,,,definition,example
                fields = [word, "", "", definition, f"Example for {word}"] + [""] * 10
                flds = "\x1f".join(fields)
                cursor.execute("INSERT INTO notes (flds) VALUES (?)", (flds,))
            
            conn.commit()
            conn.close()
            
            # Create ZIP with database
            with tempfile.NamedTemporaryFile(suffix=".apkg", delete=False) as zip_tmp:
                with zipfile.ZipFile(zip_tmp, "w") as z:
                    z.write(db_tmp.name, "collection.anki2")
                
                zip_tmp.flush()
                with open(zip_tmp.name, "rb") as f:
                    content = f.read()
                
                os.unlink(zip_tmp.name)
            
            os.unlink(db_tmp.name)
            
            return content

    @patch("ai_language_tutor.services.decks.service.APKGParser")
    def test_import_apkg_parser_integration(self, mock_parser_class):
        """Test integration with APKGParser."""
        mock_deck_repo = Mock(spec=DeckRepository)
        mock_card_service = Mock(spec=CardService)
        
        mock_deck = Mock(spec=Deck)
        mock_deck.id = 1
        mock_deck.name = "Test Deck"
        mock_deck_repo.get_by_id.return_value = mock_deck
        
        # Mock parser and its result
        mock_parser = Mock()
        mock_result = Mock()
        mock_result.cards = [
            Mock(front="word1", back="def1", example=None),
            Mock(front="word2", back="def2", example="example2"),
        ]
        mock_result.total_notes = 2
        mock_result.parse_errors = []
        mock_parser.parse.return_value = mock_result
        mock_parser_class.return_value = mock_parser
        
        mock_card_service.create_card.return_value = {"id": 1}
        
        service = DeckService(mock_deck_repo)
        test_content = self._create_test_apkg(["word"], ["def"])
        
        result = service.import_apkg(1, "u1", test_content, mock_card_service)
        
        # Verify parser was called
        mock_parser_class.assert_called_once_with(test_content)
        mock_parser.parse.assert_called_once()
        
        # Verify card service calls
        assert mock_card_service.create_card.call_count == 2
        mock_card_service.create_card.assert_any_call(
            front="word1",
            back="def1",
            deck_id=1,
            example=None,
            user_id="u1",
            support_language="ru",
        )
        mock_card_service.create_card.assert_any_call(
            front="word2",
            back="def2",
            deck_id=1,
            example="example2",
            user_id="u1",
            support_language="ru",
        )
        
        assert result["imported"] == 2
        assert result["total_notes"] == 2