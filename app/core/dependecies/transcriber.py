from ai_language_tutor.transcriber import Transcriber, OpenAITranscriber


def get_transcriber() -> Transcriber:
    return OpenAITranscriber()
