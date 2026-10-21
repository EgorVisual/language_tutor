from abc import ABC, abstractmethod


class Transcriber(ABC):
    @abstractmethod
    def transcribe(self, audio: bytes, language: str | None = None) -> str:
        ...
