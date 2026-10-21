from typing import Any
from datetime import datetime, timezone

from ai_language_tutor.languages.registry import (
    DEFAULT_SUPPORT_LANGUAGE,
    DEFAULT_LEARNING_LANGUAGE,
    is_registered,
)
from ai_language_tutor.services.cards.service import CardService, CardAlreadyExistsError
from ai_language_tutor.services.decks.utils.txt_parser import TxtParser
from ai_language_tutor.services.decks.utils.apkg_parser import APKGParser
from ai_language_tutor.services.decks.mappers.deck_mapper import deck_to_dict
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository


class DeckNotFoundError(Exception):
    pass


class DeckNotEmptyError(Exception):
    pass


class UnknownLanguageError(Exception):
    pass


class DeckService:
    def __init__(self, repository: DeckRepository) -> None:
        self._repository = repository

    def create_deck(self, user_id: str, name: str, language: str = DEFAULT_LEARNING_LANGUAGE) -> dict[str, Any]:
        if not is_registered(language):
            raise UnknownLanguageError(language)
        deck = self._repository.create(user_id, name, language)
        result: dict[str, Any] = deck_to_dict(deck)
        return result

    def update_language(self, deck_id: int, user_id: str, language: str) -> dict[str, Any]:
        if not is_registered(language):
            raise UnknownLanguageError(language)
        deck = self._repository.get_by_id(deck_id, user_id)
        if deck is None:
            raise DeckNotFoundError(deck_id)
        if self._repository.count_cards(deck_id) > 0:
            raise DeckNotEmptyError(deck_id)
        self._repository.update_language(deck_id, user_id, language)
        updated = self._repository.get_by_id(deck_id, user_id)
        if updated is None:
            raise DeckNotFoundError(deck_id)
        result: dict[str, Any] = deck_to_dict(updated)
        return result

    def list_decks(self, user_id: str) -> list[dict[str, Any]]:
        now = datetime.now(timezone.utc)
        return [
            deck_to_dict(
                deck,
                card_count=total,
                due_count=due,
                avg_difficulty=float(avg) if avg is not None else None,
                scored_count=scored,
                unscored_count=unscored,
            )
            for deck, total, due, avg, scored, unscored in self._repository.fetch_with_stats(user_id, now)
        ]

    def get_deck(self, deck_id: int, user_id: str) -> dict[str, Any] | None:
        deck = self._repository.get_by_id(deck_id, user_id)
        if deck is None:
            return None
        result: dict[str, Any] = deck_to_dict(deck)
        return result

    def rename_deck(self, deck_id: int, user_id: str, name: str) -> bool:
        return self._repository.rename(deck_id, user_id, name)  # type: ignore[no-any-return]

    def delete_deck(self, deck_id: int, user_id: str) -> bool:
        return self._repository.delete(deck_id, user_id)  # type: ignore[no-any-return]

    def import_apkg(
        self,
        deck_id: int,
        user_id: str,
        file_content: bytes,
        card_service: CardService,
        max_file_size_mb: int = 250,
        support_language: str = DEFAULT_SUPPORT_LANGUAGE,
    ) -> dict[str, Any]:
        """Import cards from APKG file into specified deck."""
        import time
        start_time = time.time()
        
        # Check if deck exists
        deck = self._repository.get_by_id(deck_id, user_id)
        if deck is None:
            raise ValueError(f"Deck with id {deck_id} does not exist")

        # Validate file size
        if not APKGParser.validate_file_size(file_content, max_file_size_mb):
            raise ValueError(f"File exceeds maximum size limit ({max_file_size_mb}MB)")

        # Quick validation - check if it looks like an APKG file
        try:
            import io
            import zipfile
            zipfile.ZipFile(io.BytesIO(file_content))
        except zipfile.BadZipFile:
            raise ValueError("File is not a valid ZIP archive")
        except Exception:
            pass  # Other errors will be caught during parsing

        # Parse APKG file
        parser = APKGParser(file_content)
        result = parser.parse()

        # Import cards
        imported = 0
        failed = 0
        duplicate_skipped = 0
        errors: list[str] = []

        for i, apkg_card in enumerate(result.cards):
            try:
                card_service.create_card(
                    front=apkg_card.front,
                    back=apkg_card.back,
                    deck_id=deck_id,
                    example=apkg_card.example,
                    user_id=user_id,
                    support_language=support_language,
                )
                imported += 1
            except CardAlreadyExistsError:
                # Duplicate card - skip silently as per requirements
                duplicate_skipped += 1
            except Exception as e:
                failed += 1
                errors.append(f"Card {i+1} ('{apkg_card.front[:30]}...'): {str(e)[:100]}")

        # Add parse errors to errors list
        errors.extend(result.parse_errors)

        end_time = time.time()
        processing_time = end_time - start_time

        return {
            "deck_id": deck_id,
            "deck_name": deck.name,
            "imported": imported,
            "failed": failed,
            "duplicate_skipped": duplicate_skipped,
            "total_attempted": len(result.cards),
            "total_notes": result.total_notes,
            "success_rate": (imported / len(result.cards) * 100) if result.cards else 0,
            "processing_time_seconds": round(processing_time, 2),
            "cards_per_second": round(imported / processing_time, 2) if processing_time > 0 else 0,
            "errors": errors[:20],  # Limit error list size
            "has_more_errors": len(errors) > 20,
            "error_count": len(errors)
        }

    def import_txt(
        self,
        deck_id: int,
        user_id: str,
        file_content: bytes,
        card_service: CardService,
        max_file_size_mb: int = 50,
        support_language: str = DEFAULT_SUPPORT_LANGUAGE,
    ) -> dict[str, Any]:
        import time
        start_time = time.time()

        deck = self._repository.get_by_id(deck_id, user_id)
        if deck is None:
            raise ValueError(f"Deck with id {deck_id} does not exist")

        max_size_bytes = max_file_size_mb * 1024 * 1024
        if len(file_content) > max_size_bytes:
            raise ValueError(f"File exceeds maximum size limit ({max_file_size_mb}MB)")

        text_preview = file_content[:2000].decode("utf-8", errors="ignore")
        if "#separator:" not in text_preview:
            raise ValueError("Invalid TXT file: missing #separator directive")

        parser = TxtParser(file_content)
        result = parser.parse()

        imported = 0
        failed = 0
        duplicate_skipped = 0
        errors: list[str] = []

        for i, txt_card in enumerate(result.cards):
            try:
                card_service.create_card(
                    front=txt_card.front,
                    back=txt_card.back,
                    deck_id=deck_id,
                    transcription=txt_card.transcription,
                    example=txt_card.example,
                    part_of_speech=txt_card.part_of_speech,
                    user_id=user_id,
                    support_language=support_language,
                )
                imported += 1
            except CardAlreadyExistsError:
                duplicate_skipped += 1
            except Exception as e:
                failed += 1
                errors.append(f"Card {i+1} ('{txt_card.front[:30]}...'): {e!s}"[:100])

        errors.extend(result.parse_errors)

        end_time = time.time()
        processing_time = end_time - start_time

        return {
            "deck_id": deck_id,
            "deck_name": deck.name,
            "imported": imported,
            "failed": failed,
            "duplicate_skipped": duplicate_skipped,
            "total_attempted": len(result.cards),
            "success_rate": (imported / len(result.cards) * 100) if result.cards else 0,
            "processing_time_seconds": round(processing_time, 2),
            "cards_per_second": round(imported / processing_time, 2) if processing_time > 0 else 0,
            "errors": errors[:20],
            "has_more_errors": len(errors) > 20,
            "error_count": len(errors),
        }
