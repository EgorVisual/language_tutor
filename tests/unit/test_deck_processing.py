from unittest.mock import Mock, AsyncMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from ai_language_tutor.domain.card import Card
from ai_language_tutor.domain.deck import Deck
from ai_language_tutor.services.cards.service import DeckNotFoundError
from ai_language_tutor.services.decks.processing.service import DeckProcessingService
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.services.decks.translation.translator import TranslatedWord


def make_card(
    card_id: int,
    front: str,
    back: str = "meaning",
    translations: dict[str, str] | None = None,
) -> Mock:
    card = Mock()
    card.id = card_id
    card.front = front
    card.back = back
    card.translations = translations or {}
    return card


def build_service(
    cards: list[Mock],
    translator: AsyncMock | None = None,
) -> tuple[DeckProcessingService, AsyncMock, AsyncMock]:
    card_repo = AsyncMock()
    card_repo.fetch_all.return_value = cards
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=1, language="en")
    translator = translator or AsyncMock()
    service = DeckProcessingService(card_repo, deck_repo, translator)
    return service, card_repo, translator


async def test_raises_when_deck_missing() -> None:
    card_repo = AsyncMock()
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = None
    service = DeckProcessingService(card_repo, deck_repo, AsyncMock())

    with pytest.raises(DeckNotFoundError):
        await service.process_deck(99, "u1", ["translate"])


async def test_translate_operation_only_touches_untranslated_cards() -> None:
    untranslated = make_card(1, "alpha")
    translated = make_card(2, "beta", translations={"ru": "бета"})
    translator = AsyncMock()
    translator.translate_batch.return_value = [TranslatedWord(word="alpha", translation="альфа")]
    service, card_repo, _ = build_service([untranslated, translated], translator=translator)

    result = await service.process_deck(1, "u1", ["translate"])

    assert result == {"translated": 1, "failed": 0, "total": 1, "overwrite_all": False}
    card_repo.update_translation.assert_awaited_once_with(1, "альфа", "ru")


async def test_overwrite_all_processes_every_card() -> None:
    first = make_card(1, "alpha", translations={"ru": "альфа"})
    second = make_card(2, "beta", translations={"ru": "бета"})
    translator = AsyncMock()
    translator.translate_batch.return_value = [
        TranslatedWord(word="alpha", translation="альфа2"),
        TranslatedWord(word="beta", translation="бета2"),
    ]
    service, card_repo, _ = build_service([first, second], translator=translator)

    result = await service.process_deck(1, "u1", ["translate"], overwrite_all=True)

    assert result == {"translated": 2, "failed": 0, "total": 2, "overwrite_all": True}
    assert card_repo.update_translation.call_count == 2


async def test_counts_unparsed_cards_as_failed() -> None:
    first = make_card(1, "alpha")
    second = make_card(2, "beta")
    translator = AsyncMock()
    translator.translate_batch.return_value = [TranslatedWord(word="alpha", translation="альфа")]
    service, card_repo, _ = build_service([first, second], translator=translator)

    result = await service.process_deck(1, "u1", ["translate"])

    assert result == {"translated": 1, "failed": 1, "total": 2, "overwrite_all": False}
    card_repo.update_translation.assert_awaited_once_with(1, "альфа", "ru")


async def test_translate_all_untranslated_cards_without_limit() -> None:
    cards = [make_card(i, f"word{i}") for i in range(1, 121)]
    translator = AsyncMock()
    translator.translate_batch.return_value = [
        TranslatedWord(word=f"word{i}", translation=f"перевод{i}") for i in range(1, 121)
    ]
    service, card_repo, _ = build_service(cards, translator=translator)

    result = await service.process_deck(1, "u1", ["translate"])

    assert result == {"translated": 120, "failed": 0, "total": 120, "overwrite_all": False}
    assert card_repo.update_translation.call_count == 120
    batch_sizes = [len(call.args[0]) for call in translator.translate_batch.call_args_list]
    assert sum(batch_sizes) == 120


async def _create_deck(session: AsyncSession, user_id: str = "u1") -> int:
    result = await session.execute(Deck.__table__.insert().values(name="D", user_id=user_id))
    await session.commit()
    return int(result.inserted_primary_key[0])


async def _add_card(session: AsyncSession, deck_id: int, front: str, is_draft: bool = False) -> None:
    await session.execute(
        Card.__table__.insert().values(
            front=front,
            back="back",
            deck_id=deck_id,
            translations={},
            is_draft=is_draft,
        )
    )
    await session.commit()


async def test_process_deck_excludes_draft_cards(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        await _add_card(session, deck_id, "alpha")
        await _add_card(session, deck_id, "beta", is_draft=True)

        deck_repo = AsyncMock()
        deck_repo.get_by_id.return_value = Mock(id=deck_id, language="en")
        translator = AsyncMock()
        translator.translate_batch.return_value = [TranslatedWord(word="alpha", translation="альфа")]
        service = DeckProcessingService(CardRepository(session), deck_repo, translator)

        result = await service.process_deck(deck_id, "u1", ["translate"])

        assert result == {"translated": 1, "failed": 0, "total": 1, "overwrite_all": False}
        translator.translate_batch.assert_awaited_once_with(
            [("alpha", "back")],
            source_language="en",
            target_language="ru",
        )
