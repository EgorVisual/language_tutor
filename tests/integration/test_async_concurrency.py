import time
from types import SimpleNamespace
import asyncio
from unittest.mock import AsyncMock, patch

from ai_language_tutor.services.decks.translation.openrouter_translator import OpenRouterWordTranslator


async def test_concurrent_llm_calls_do_not_block_each_other() -> None:
    delay = 0.1
    calls = 10

    async def slow_create(**kwargs: object) -> SimpleNamespace:
        await asyncio.sleep(delay)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="[]"))])

    client = AsyncMock()
    client.chat.completions.create = slow_create

    translator = OpenRouterWordTranslator(model="test")

    start = time.monotonic()
    with patch("ai_language_tutor.services.decks.translation.openrouter_translator.openrouter_client", client):
        results = await asyncio.gather(*[translator.translate_batch([(f"word{i}", "")]) for i in range(calls)])
    elapsed = time.monotonic() - start

    assert all(result == [] for result in results)
    assert elapsed < delay * calls / 2
