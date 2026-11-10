import io
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from core.config import SETTINGS
from ai_language_tutor.transcriber.groq_transcriber import GroqTranscriber, _decode_to_wav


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
