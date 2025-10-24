import io

from ai_language_tutor.transcriber import Transcriber
from pydub import AudioSegment
from core.openai import openai_client


class OpenAITranscriber(Transcriber):
    def transcribe(self, audio: bytes) -> str:
        audio_buffer = io.BytesIO(audio)
        segmented_audio = AudioSegment.from_file(audio_buffer, format="webm")

        segmented_audio_buffer = io.BytesIO()
        segmented_audio_buffer.name = "audio.wav"
        segmented_audio.export(segmented_audio_buffer, format="wav")

        transcript = openai_client.audio.transcriptions.create(
            model="whisper-1",
            file=segmented_audio_buffer,
            language="en"
        )
        return transcript.text