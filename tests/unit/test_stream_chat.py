from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from collections.abc import AsyncIterator

from api.v1.routes.language_tutor import stream_chat


class AsyncChunkIter:
    def __init__(self, chunks: list[SimpleNamespace]) -> None:
        self._chunks = iter(chunks)

    def __aiter__(self) -> "AsyncChunkIter":
        return self

    async def __anext__(self) -> SimpleNamespace:
        try:
            return next(self._chunks)
        except StopIteration:
            raise StopAsyncIteration


def make_chunk(content: str | None) -> SimpleNamespace:
    return SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=content))])


async def collect(generator: AsyncIterator[str]) -> list[str]:
    return [chunk async for chunk in generator]


async def test_stream_chat_yields_chunks_and_done_marker() -> None:
    chunks = [make_chunk("Hello"), make_chunk(" world"), make_chunk(None)]
    conv_service = AsyncMock()
    card_service = AsyncMock()

    gen = stream_chat(
        AsyncChunkIter(chunks),
        "conv1",
        "u1",
        "user text",
        conv_service,
        card_service,
        deck_id=None,
        language="en",
        support_language="ru",
    )

    events = await collect(gen)

    assert events == [
        'data: {"content": "Hello"}\n\n',
        'data: {"content": " world"}\n\n',
        "data: [DONE]\n\n",
    ]
    conv_service.save_exchange.assert_awaited_once_with("conv1", "u1", "user text", "Hello world")
    card_service.collect_from_exchange.assert_awaited_once_with(
        "Hello world",
        "u1",
        None,
        "en",
        "ru",
    )


async def test_stream_chat_does_not_offload_db_to_threadpool() -> None:
    chunks = [make_chunk("Hello"), make_chunk(None)]
    conv_service = AsyncMock()
    card_service = AsyncMock()

    gen = stream_chat(
        AsyncChunkIter(chunks),
        "conv1",
        "u1",
        "user text",
        conv_service,
        card_service,
        deck_id=None,
        language="en",
        support_language="ru",
    )

    with patch("anyio.to_thread.run_sync") as run_sync:
        await collect(gen)

    run_sync.assert_not_called()
    conv_service.save_exchange.assert_awaited_once_with("conv1", "u1", "user text", "Hello")
    card_service.collect_from_exchange.assert_awaited_once_with("Hello", "u1", None, "en", "ru")
