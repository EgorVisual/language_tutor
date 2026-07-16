from ai_language_tutor.transcriber import Transcriber, GroqTranscriber


def get_transcriber() -> Transcriber:
    return GroqTranscriber()
