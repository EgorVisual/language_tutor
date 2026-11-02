from datetime import datetime, timezone
from unittest.mock import Mock

import pytest
from ai_language_tutor.services.conversations.service import (
    ConversationService,
    ConversationDeckNotFoundError,
)


def make_conversation(language: str = "en", deck_id: int | None = None) -> Mock:
    conv = Mock()
    conv.id = "conv-1"
    conv.title = ""
    conv.profile = "general"
    conv.language = language
    conv.deck_id = deck_id
    conv.blur_enabled = False
    conv.pronunciation_enabled = True
    conv.created_at = datetime.now(timezone.utc)
    conv.updated_at = datetime.now(timezone.utc)
    return conv


def test_create_conversation_uses_deck_language() -> None:
    repository = Mock()
    repository.create.return_value = make_conversation(language="ja", deck_id=7)
    deck_repository = Mock()
    deck_repository.get_by_id.return_value = Mock(id=7, language="ja")
    service = ConversationService(repository, deck_repository)

    result = service.create_conversation("u1", language="en", deck_id=7)

    repository.create.assert_called_once_with(
        user_id="u1",
        profile="general",
        blur_enabled=False,
        pronunciation_enabled=True,
        language="ja",
        deck_id=7,
    )
    assert result["language"] == "ja"
    assert result["deck_id"] == 7


def test_create_conversation_without_deck_keeps_language() -> None:
    repository = Mock()
    repository.create.return_value = make_conversation(language="en")
    deck_repository = Mock()
    service = ConversationService(repository, deck_repository)

    result = service.create_conversation("u1", language="en")

    repository.create.assert_called_once_with(
        user_id="u1",
        profile="general",
        blur_enabled=False,
        pronunciation_enabled=True,
        language="en",
        deck_id=None,
    )
    assert result["language"] == "en"
    assert result["deck_id"] is None


def test_create_conversation_with_unknown_deck_raises() -> None:
    repository = Mock()
    deck_repository = Mock()
    deck_repository.get_by_id.return_value = None
    service = ConversationService(repository, deck_repository)

    with pytest.raises(ConversationDeckNotFoundError):
        service.create_conversation("u1", language="en", deck_id=404)

    repository.create.assert_not_called()


def test_create_conversation_without_deck_repository_rejects_deck() -> None:
    service = ConversationService(Mock())

    with pytest.raises(ConversationDeckNotFoundError):
        service.create_conversation("u1", deck_id=1)


def test_ensure_conversation_creates_with_language_when_missing() -> None:
    repository = Mock()
    repository.create.return_value = make_conversation(language="de")
    service = ConversationService(repository)

    conv_id = service.ensure_conversation(None, "u1", language="de")

    assert conv_id == "conv-1"
    repository.create.assert_called_once_with("u1", language="de", deck_id=None)


def test_ensure_conversation_keeps_existing_language() -> None:
    repository = Mock()
    repository.get_by_id.return_value = make_conversation(language="en")
    service = ConversationService(repository)

    conv_id = service.ensure_conversation("conv-1", "u1", language="ja")

    assert conv_id == "conv-1"
    repository.create.assert_not_called()
