from typing import TYPE_CHECKING


if TYPE_CHECKING:
    from .service import DeckService


__all__ = ["DeckService"]


def __getattr__(name: str) -> object:
    if name == "DeckService":
        from .service import DeckService

        return DeckService
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
