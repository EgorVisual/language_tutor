"""Unit tests for APKG parser"""

import pytest
from unittest.mock import Mock, patch, MagicMock

# Mock the imports to avoid dependency issues
import sys

# Create mock modules
class MockPydanticBaseModel:
    def __init__(self, **kwargs):
        pass

class MockDataclass:
    def __init__(self, **kwargs):
        pass

# Mock modules before importing APKGParser
sys.modules['pydantic'] = Mock()
sys.modules['pydantic'].BaseModel = MockPydanticBaseModel
sys.modules['dataclasses'] = Mock()
sys.modules['dataclasses'].dataclass = MockDataclass

from ai_language_tutor.services.decks.utils.apkg_parser import APKGParser, ApkgCard


class TestAPKGParserUnit:
    """Unit tests for APKGParser class"""
    
    def test_validate_file_size(self):
        """Test file size validation"""
        parser = APKGParser(b"test", "test.apkg")
        
        # Test within limit
        parser._validate_file_size(240 * 1024 * 1024)  # 240MB
        
        # Test at limit
        parser._validate_file_size(250 * 1024 * 1024)  # 250MB
        
        # Test over limit
        with pytest.raises(ValueError, match="exceeds maximum size"):
            parser._validate_file_size(251 * 1024 * 1024)  # 251MB
    
    def test_clean_html(self):
        """Test HTML cleaning"""
        parser = APKGParser(b"test", "test.apkg")
        
        test_cases = [
            ("<b>bold</b>", "bold"),
            ("<i>italic</i>", "italic"),
            ("<u>underline</u>", "underline"),
            ("<br>", ""),
            ("<br/>", ""),
            ("<br />", ""),
            ("<div>text</div>", "text"),
            ("&nbsp;", " "),
            ("&amp;", "&"),
            ("&lt;", "<"),
            ("&gt;", ">"),
            ("<span class='test'>text</span>", "text"),
            ("<a href='#'>link</a>", "link"),
            ("text with<br>newline", "text withnewline"),
            ("", ""),
            (None, ""),
        ]
        
        for input_text, expected in test_cases:
            result = parser._clean_html(input_text)
            assert result == expected, f"Failed for: {input_text}"
    
    def test_try_toefl_mapping(self):
        """Test TOEFL field mapping"""
        parser = APKGParser(b"test", "test.apkg")
        
        # Valid TOEFL format (15+ fields)
        fields = ["word", "pronunciation", "sound", "definition", "example"] + [""] * 10
        result = parser._try_toefl_mapping(fields)
        
        assert result is not None
        assert result.front == "word"
        assert result.back == "definition"
        assert result.example == "example"
        
        # Invalid (less than 15 fields)
        result = parser._try_toefl_mapping(["word", "definition"])
        assert result is None
    
    def test_try_basic_mapping(self):
        """Test basic field mapping"""
        parser = APKGParser(b"test", "test.apkg")
        
        # Test case 1: First non-empty field -> front
        fields = ["", "word", "definition with spaces"]
        result = parser._try_basic_mapping(fields)
        assert result is not None
        assert result.front == "word"
        assert result.back == "definition with spaces"
        
        # Test case 2: Field with spaces -> back, next -> example
        fields = ["word", "definition with spaces", "example sentence"]
        result = parser._try_basic_mapping(fields)
        assert result is not None
        assert result.front == "word"
        assert result.back == "definition with spaces"
        assert result.example == "example sentence"
        
        # Test case 3: No suitable back field
        fields = ["word", "short", "anothershort"]
        result = parser._try_basic_mapping(fields)
        assert result is not None
        assert result.front == "word"
        assert result.back == "anothershort"  # Last field becomes back
        assert result.example is None
    
    def test_create_card(self):
        """Test card creation"""
        parser = APKGParser(b"test", "test.apkg")
        
        card = parser._create_card("front", "back", "example", ["f1", "f2"])
        
        assert isinstance(card, ApkgCard)
        assert card.front == "front"
        assert card.back == "back"
        assert card.example == "example"
        assert card.raw_fields == ["f1", "f2"]
    
    def test_parse_note_fields(self):
        """Test note field parsing"""
        parser = APKGParser(b"test", "test.apkg")
        
        # Test TOEFL format
        flds = "word\x1fpronunciation\x1fsound\x1fdefinition\x1fexample\x1f" + "\x1f" * nearly parse
        result = parser._parse_note_fields(flds)
        assert len(result) == 1
        assert result[0].front == "word"
        
        # Test basic format
        flds = "word\x1fdefinition with spaces\x1fexample sentence"
        result = parser._parse_note_fields(flds)
        assert len(result) == 1
        
        # Test empty note
        result = parser._parse_note_fields("")
        assert len(result) == 0
        
        # Test note with only empty fields
        result = parser._parse_note_fields("\x1f\x1f\x1f")
        assert len(result) == 0
    
    def test_get_apkg_info_valid(self):
        """Test getting APKG file info"""
        with patch('zipfile.ZipFile') as mock_zip:
            mock_zip_instance = MagicMock()
            mock_zip_instance.namelist.return_value = [
                'collection.anki2',
                'media',
                'otherfile.txt'
            ]
            mock_zip.return_value.__enter__.return_value = mock_zip_instance
            
            parser = APKGParser(b"test", "test.apkg")
            info = parser.get_apkg_info()
            
            assert info["is_valid"] is True
            assert info["has_media"] is True
            assert info["file_count"] == 3
    
    def test_get_apkg_info_invalid(self):
        """Test getting info from invalid APKG"""
        with patch('zipfile.ZipFile', side_effect=Exception("Invalid ZIP")):
            parser = APKGParser(b"test", "test.apkg")
            info = parser.get_apkg_info()
            
            assert info["is_valid"] is False
            assert "error" in info