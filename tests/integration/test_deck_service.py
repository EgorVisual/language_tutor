from unittest.mock import Mock

from ai_language_tutor.services.decks.service import DeckService


def build_service(repo: Mock) -> DeckService:
    return DeckService(repository=repo)


def test_create_deck_serializes_created_deck() -> None:
    deck = Mock()
    deck.id = 3
    deck.name = "Phrasal Verbs"
    deck.created_at.isoformat.return_value = "2026-08-14T12:00:00+00:00"
    deck.updated_at.isoformat.return_value = "2026-08-14T12:00:00+00:00"
    repo = Mock()
    repo.create.return_value = deck
    service = build_service(repo)

    result = service.create_deck("u1", "Phrasal Verbs")

    assert result["id"] == 3
    assert result["name"] == "Phrasal Verbs"
    repo.create.assert_called_once_with("u1", "Phrasal Verbs")


def test_list_decks_includes_card_counts() -> None:
    deck = Mock()
    deck.id = 1
    deck.name = "General"
    deck.created_at.isoformat.return_value = "2026-08-14T12:00:00+00:00"
    deck.updated_at.isoformat.return_value = "2026-08-14T12:00:00+00:00"
    repo = Mock()
    repo.fetch_with_stats.return_value = [(deck, 10, 3, 4.5, 7, 3)]
    service = build_service(repo)

    result = service.list_decks("u1")

    assert len(result) == 1
    assert result[0]["card_count"] == 10
    assert result[0]["due_count"] == 3


def test_rename_deck_delegates_to_repository() -> None:
    repo = Mock()
    repo.rename.return_value = True
    service = build_service(repo)

    assert service.rename_deck(1, "u1", "New name") is True
    repo.rename.assert_called_once_with(1, "u1", "New name")


def test_delete_deck_delegates_to_repository() -> None:
    repo = Mock()
    repo.delete.return_value = True
    service = build_service(repo)

    assert service.delete_deck(1, "u1") is True
    repo.delete.assert_called_once_with(1, "u1")
