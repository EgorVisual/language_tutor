"""Integration tests for APKG import API"""

from types import SimpleNamespace
from unittest.mock import Mock, AsyncMock, patch

import pytest
from fastapi import UploadFile, HTTPException
from ai_language_tutor.services.cards.service import CardService
from ai_language_tutor.services.decks.service import DeckService

from api.v1.routes.decks import import_apkg


class TestAPKGImportAPI:
    """Integration tests for APKG import API endpoint"""

    @pytest.mark.asyncio
    async def test_import_apkg_success(self, fake_user: SimpleNamespace) -> None:
        """Test successful APKG import"""
        # Mock dependencies
        mock_deck_service = AsyncMock(spec=DeckService)
        mock_card_service = Mock(spec=CardService)

        # Mock successful import
        mock_deck_service.import_apkg.return_value = {
            "deck_id": 1,
            "deck_name": "Test Deck",
            "imported": 100,
            "failed": 5,
            "duplicate_skipped": 15,
            "total_attempted": 120,
            "total_notes": 120,
            "success_rate": 83.33,
            "processing_time_seconds": 12.5,
            "cards_per_second": 9.6,
            "errors": ["Card 45: missing required fields"],
            "has_more_errors": False,
            "error_count": 1,
        }

        # Create mock file
        mock_file = AsyncMock(spec=UploadFile)
        mock_file.filename = "test.apkg"
        mock_file.read.return_value = b"fake apkg content"

        # Call endpoint
        with patch("zipfile.ZipFile"):
            result = await import_apkg(
                deck_id=1,
                file=mock_file,
                current_user=fake_user,
                deck_service=mock_deck_service,
                card_service=mock_card_service,
            )

        # Verify
        assert result.imported == 100
        assert result.failed == 5
        assert result.duplicate_skipped == 15
        assert result.total_attempted == 120
        assert result.success_rate == 83.33
        mock_deck_service.import_apkg.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_import_apkg_invalid_extension(self, fake_user: SimpleNamespace) -> None:
        """Test import with invalid file extension"""
        mock_deck_service = AsyncMock(spec=DeckService)
        mock_card_service = Mock(spec=CardService)

        mock_file = AsyncMock(spec=UploadFile)
        mock_file.filename = "test.zip"  # Wrong extension

        with pytest.raises(HTTPException) as exc:
            await import_apkg(
                deck_id=1,
                file=mock_file,
                current_user=fake_user,
                deck_service=mock_deck_service,
                card_service=mock_card_service,
            )

        assert exc.value.status_code == 400
        assert "APKG file" in exc.value.detail

    @pytest.mark.asyncio
    async def test_import_apkg_file_too_large(self, fake_user: SimpleNamespace) -> None:
        """Test import with file exceeding size limit"""
        mock_deck_service = AsyncMock(spec=DeckService)
        mock_card_service = Mock(spec=CardService)

        mock_file = AsyncMock(spec=UploadFile)
        mock_file.filename = "test.apkg"
        # Create content larger than 250MB
        large_content = b"x" * (251 * 1024 * 1024)
        mock_file.read.return_value = large_content

        with pytest.raises(HTTPException) as exc:
            await import_apkg(
                deck_id=1,
                file=mock_file,
                current_user=fake_user,
                deck_service=mock_deck_service,
                card_service=mock_card_service,
            )

        assert exc.value.status_code == 400
        assert "250MB" in exc.value.detail

    @pytest.mark.asyncio
    async def test_import_apkg_invalid_zip(self, fake_user: SimpleNamespace) -> None:
        """Test import with invalid ZIP file"""
        mock_deck_service = AsyncMock(spec=DeckService)
        mock_card_service = Mock(spec=CardService)

        mock_file = AsyncMock(spec=UploadFile)
        mock_file.filename = "test.apkg"
        mock_file.read.return_value = b"not a zip file"

        with pytest.raises(HTTPException) as exc:
            await import_apkg(
                deck_id=1,
                file=mock_file,
                current_user=fake_user,
                deck_service=mock_deck_service,
                card_service=mock_card_service,
            )

        assert exc.value.status_code == 400
        assert "ZIP archive" in exc.value.detail

    @pytest.mark.asyncio
    async def test_import_apkg_deck_service_error(self, fake_user: SimpleNamespace) -> None:
        """Test import when deck service raises ValueError"""
        mock_deck_service = AsyncMock(spec=DeckService)
        mock_card_service = Mock(spec=CardService)

        mock_file = AsyncMock(spec=UploadFile)
        mock_file.filename = "test.apkg"
        mock_file.read.return_value = b"valid zip content"

        # Mock zipfile validation
        with patch("zipfile.ZipFile"):
            # Mock deck service error
            mock_deck_service.import_apkg.side_effect = ValueError("Deck with id 999 not found")

            with pytest.raises(HTTPException) as exc:
                await import_apkg(
                    deck_id=999,
                    file=mock_file,
                    current_user=fake_user,
                    deck_service=mock_deck_service,
                    card_service=mock_card_service,
                )

        assert exc.value.status_code == 404

    @pytest.mark.asyncio
    async def test_import_apkg_unexpected_error(self, fake_user: SimpleNamespace) -> None:
        """Test import with unexpected error"""
        mock_deck_service = AsyncMock(spec=DeckService)
        mock_card_service = Mock(spec=CardService)

        mock_file = AsyncMock(spec=UploadFile)
        mock_file.filename = "test.apkg"
        mock_file.read.return_value = b"valid zip content"

        # Mock zipfile validation
        with patch("zipfile.ZipFile"):
            # Mock unexpected error
            mock_deck_service.import_apkg.side_effect = Exception("Unexpected error")

            with pytest.raises(HTTPException) as exc:
                await import_apkg(
                    deck_id=1,
                    file=mock_file,
                    current_user=fake_user,
                    deck_service=mock_deck_service,
                    card_service=mock_card_service,
                )

        assert exc.value.status_code == 500
        assert "Internal server error" in exc.value.detail

    @pytest.mark.asyncio
    async def test_import_apkg_no_filename(self, fake_user: SimpleNamespace) -> None:
        """Test import with no filename"""
        mock_deck_service = AsyncMock(spec=DeckService)
        mock_card_service = Mock(spec=CardService)

        mock_file = AsyncMock(spec=UploadFile)
        mock_file.filename = None  # No filename

        with pytest.raises(HTTPException) as exc:
            await import_apkg(
                deck_id=1,
                file=mock_file,
                current_user=fake_user,
                deck_service=mock_deck_service,
                card_service=mock_card_service,
            )

        assert exc.value.status_code == 400
        assert "APKG file" in exc.value.detail
