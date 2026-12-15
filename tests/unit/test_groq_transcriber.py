import io
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from core.config import SETTINGS
from ai_language_tutor.transcriber.groq_transcriber import GroqTranscriber, _decode_to_wav

from tests.cache_stub import DictCache


async def test_transcribe_offloads_decode_and_awaits_groq() -> None:
    audio = b"raw-audio"
    wav_buffer = io.BytesIO(b"wav")

    run_sync = AsyncMock(return_value=wav_buffer)
    create_mock = AsyncMock(return_value=SimpleNamespace(text="hello"))
    client_mock = AsyncMock()
    client_mock.audio.transcriptions.create = create_mock

    with (
        patch("anyio.to_thread.run_sync", run_sync),
        patch("ai_language_tutor.transcriber.groq_transcriber.groq_client", client_mock),
    ):
        transcriber = GroqTranscriber()
        result = await transcriber.transcribe(audio, language="en")

    assert result == "hello"
    run_sync.assert_awaited_once_with(_decode_to_wav, audio)
    create_mock.assert_awaited_once_with(
        model=SETTINGS.GROQ.DEFAULT_MODEL,
        file=wav_buffer,
        language="en",
    )


async def test_transcribe_uses_cache_on_repeat() -> None:
    audio = b"raw-audio"
    wav_buffer = io.BytesIO(b"wav")
    run_sync = AsyncMock(return_value=wav_buffer)
    create_mock = AsyncMock(return_value=SimpleNamespace(text="hello"))
    client_mock = AsyncMock()
    client_mock.audio.transcriptions.create = create_mock

    with (
        patch("anyio.to_thread.run_sync", run_sync),
        patch("ai_language_tutor.transcriber.groq_transcriber.groq_client", client_mock),
    ):
        transcriber = GroqTranscriber(cache=DictCache())
        first = await transcriber.transcribe(audio, language="en")
        second = await transcriber.transcribe(audio, language="en")

    assert first == "hello"
    assert second == "hello"
    create_mock.assert_awaited_once()


async def test_transcribe_stores_text_with_stt_ttl() -> None:
    audio = b"raw-audio"
    wav_buffer = io.BytesIO(b"wav")
    run_sync = AsyncMock(return_value=wav_buffer)
    create_mock = AsyncMock(return_value=SimpleNamespace(text="hello"))
    client_mock = AsyncMock()
    client_mock.audio.transcriptions.create = create_mock
    cache = AsyncMock()
    cache.get_text.return_value = None

    with (
        patch("anyio.to_thread.run_sync", run_sync),
        patch("ai_language_tutor.transcriber.groq_transcriber.groq_client", client_mock),
    ):
        transcriber = GroqTranscriber(cache=cache)
        result = await transcriber.transcribe(audio, language="en")

    assert result == "hello"
    cache.get_text.assert_awaited_once()
    cache.set_text.assert_awaited_once()
    assert cache.set_text.await_args.args[2] == SETTINGS.REDIS.STT_TTL_SECONDS
