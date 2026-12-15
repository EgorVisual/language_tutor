from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from ai_language_tutor.services.decks.translation.openrouter_translator import OpenRouterWordTranslator

from tests.cache_stub import DictCache


def make_completion(content: str | None) -> SimpleNamespace:
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])


def make_client(content: str | None) -> AsyncMock:
    client = AsyncMock()
    client.chat.completions.create.return_value = make_completion(content)
    return client


async def test_translate_batch_parses_valid_json() -> None:
    translator = OpenRouterWordTranslator(model="test")
    client = make_client('[{"word": "hello", "translation": "привет"}]')

    with patch("ai_language_tutor.services.decks.translation.openrouter_translator.openrouter_client", client):
        result = await translator.translate_batch([("hello", "greeting")])

    assert [(item.word, item.translation) for item in result] == [("hello", "привет")]
    client.chat.completions.create.assert_awaited_once()


async def test_translate_batch_skips_unparsable_items() -> None:
    translator = OpenRouterWordTranslator(model="test")
    client = make_client('[{"word": "hello"}, "junk", {"word": "world", "translation": "мир"}]')

    with patch("ai_language_tutor.services.decks.translation.openrouter_translator.openrouter_client", client):
        result = await translator.translate_batch([("hello", ""), ("world", "")])

    assert [item.word for item in result] == ["world"]


async def test_translate_batch_tolerates_surrounding_text() -> None:
    translator = OpenRouterWordTranslator(model="test")
    client = make_client('Here you go:\n```json\n[{"word": "cat", "translation": "кот"}]\n```')

    with patch("ai_language_tutor.services.decks.translation.openrouter_translator.openrouter_client", client):
        result = await translator.translate_batch([("cat", "animal")])

    assert [item.translation for item in result] == ["кот"]


async def test_translate_batch_empty_words_skips_llm() -> None:
    translator = OpenRouterWordTranslator(model="test")
    client = make_client("[]")

    with patch("ai_language_tutor.services.decks.translation.openrouter_translator.openrouter_client", client):
        assert await translator.translate_batch([]) == []

    client.chat.completions.create.assert_not_awaited()


async def test_translate_batch_returns_empty_on_unparsable_response() -> None:
    translator = OpenRouterWordTranslator(model="test")
    client = make_client("no json here")

    with patch("ai_language_tutor.services.decks.translation.openrouter_translator.openrouter_client", client):
        assert await translator.translate_batch([("hello", "")]) == []


async def test_translate_batch_uses_cache_on_repeat() -> None:
    translator = OpenRouterWordTranslator(model="test", cache=DictCache())
    client = make_client('[{"word": "hello", "translation": "привет"}]')

    with patch("ai_language_tutor.services.decks.translation.openrouter_translator.openrouter_client", client):
        first = await translator.translate_batch([("hello", "greeting")])
        second = await translator.translate_batch([("hello", "greeting")])

    assert [item.translation for item in first] == ["привет"]
    assert [item.translation for item in second] == ["привет"]
    client.chat.completions.create.assert_awaited_once()
