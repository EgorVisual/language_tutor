from typing import Any
from datetime import datetime, timezone

from ai_language_tutor.services.cards.service import CardService, CardAlreadyExistsError
from ai_language_tutor.services.decks.utils.apkg_parser import APKGParser
from ai_language_tutor.services.decks.mappers.deck_mapper import deck_to_dict
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository


class DeckService:
    def __init__(self, repository: DeckRepository) -> None:
        self._repository = repository

    def create_deck(self, name: str) -> dict[str, Any]:
        deck = self._repository.create(name)
        return deck_to_dict(deck)

    def list_decks(self) -> list[dict[str, Any]]:
        now = datetime.now(timezone.utc)
        return [
            deck_to_dict(deck, card_count=total, due_count=due)
            for deck, total, due in self._repository.fetch_with_stats(now)
        ]

    def get_deck(self, deck_id: int) -> dict[str, Any] | None:
        deck = self._repository.get_by_id(deck_id)
        if deck is None:
            return None
        return deck_to_dict(deck)

    def rename_deck(self, deck_id: int, name: str) -> bool:
        return self._repository.rename(deck_id, name)  # type: ignore[no-any-return]

    def delete_deck(self, deck_id: int) -> bool:
        return self._repository.delete(deck_id)  # type: ignore[no-any-return]

    def import_apkg(
        self,
        deck_id: int,
        file_content: bytes,
        card_service: CardService,
        max_file_size_mb: int = 250
    ) -> dict[str, Any]:
        """Import cards from APKG file into specified deck."""
        import time
        start_time = time.time()
        
        # Check if deck exists
        deck = self._repository.get_by_id(deck_id)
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
                    example=apkg_card.example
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
