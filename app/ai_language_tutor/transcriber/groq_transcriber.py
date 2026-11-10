import io

import anyio
from pydub import AudioSegment
from core.groq import groq_client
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
    async def transcribe(self, audio: bytes, language: str | None = None) -> str:
        wav_buffer = await anyio.to_thread.run_sync(_decode_to_wav, audio)

        transcript = await groq_client.audio.transcriptions.create(
            model=SETTINGS.GROQ.DEFAULT_MODEL,
            file=wav_buffer,
            language=language or SETTINGS.GROQ.LANGUAGE,
        )
        return transcript.text  # type: ignore[no-any-return]
