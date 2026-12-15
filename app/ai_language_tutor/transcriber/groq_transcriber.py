import io
import hashlib

import anyio
from pydub import AudioSegment
from core.groq import groq_client
from core.cache import Cache
from core.config import SETTINGS
from ai_language_tutor.transcriber.transcriber import Transcriber


def _decode_to_wav(audio: bytes) -> io.BytesIO:
    audio_buffer = io.BytesIO(audio)
    segmented_audio = AudioSegment.from_file(audio_buffer)

    wav_buffer = io.BytesIO()
    segmented_audio.export(wav_buffer, format="wav")
    wav_buffer.name = "audio.wav"
    wav_buffer.seek(0)
    return wav_buffer


class GroqTranscriber(Transcriber):
    def __init__(self, cache: Cache | None = None) -> None:
        self._cache = cache

    async def transcribe(self, audio: bytes, language: str | None = None) -> str:
        lang = language or SETTINGS.GROQ.LANGUAGE
        cache_key = self._stt_key(audio, lang)

        if self._cache is not None:
            cached: str | None = await self._cache.get_text(cache_key)
            if cached is not None:
                return cached

        wav_buffer = await anyio.to_thread.run_sync(_decode_to_wav, audio)

        transcript = await groq_client.audio.transcriptions.create(
            model=SETTINGS.GROQ.DEFAULT_MODEL,
            file=wav_buffer,
            language=lang,
        )
        text: str = transcript.text

        if self._cache is not None and text:
            await self._cache.set_text(cache_key, text, SETTINGS.REDIS.STT_TTL_SECONDS)
        return text

    @staticmethod
    def _stt_key(audio: bytes, language: str | None) -> str:
        digest = hashlib.sha256(audio).hexdigest()
        return f"stt:{digest}:{language}:{SETTINGS.GROQ.DEFAULT_MODEL}"
