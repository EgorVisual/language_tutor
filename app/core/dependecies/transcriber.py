from core.dependecies.cache import get_cache
from ai_language_tutor.transcriber import Transcriber, GroqTranscriber


def get_transcriber() -> Transcriber:
    return GroqTranscriber(cache=get_cache())
