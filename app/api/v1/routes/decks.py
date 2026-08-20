from http import HTTPStatus
from typing import Any

from fastapi import Depends, APIRouter, HTTPException
from core.dependecies.decks import get_deck_service
from ai_language_tutor.services.decks.service import DeckService

from api.v1.scheme.decks import DeckRequest


router = APIRouter(prefix="/decks")


@router.get("/", status_code=HTTPStatus.OK)
async def list_decks(
    deck_service: DeckService = Depends(get_deck_service),  # noqa: B008
) -> list[dict[str, Any]]:
    return deck_service.list_decks()  # type: ignore[no-any-return]


@router.post("/", status_code=HTTPStatus.CREATED)
async def create_deck(
    body: DeckRequest,
    deck_service: DeckService = Depends(get_deck_service),  # noqa: B008
) -> dict[str, Any]:
    return deck_service.create_deck(body.name)  # type: ignore[no-any-return]


@router.put("/{deck_id}", status_code=HTTPStatus.OK)
async def rename_deck(
    deck_id: int,
    body: DeckRequest,
    deck_service: DeckService = Depends(get_deck_service),  # noqa: B008
) -> dict[str, Any]:
    if not deck_service.rename_deck(deck_id, body.name):
        raise HTTPException(status_code=404, detail="Deck not found")
    return {"ok": True}


@router.delete("/{deck_id}", status_code=HTTPStatus.OK)
async def delete_deck(
    deck_id: int,
    deck_service: DeckService = Depends(get_deck_service),  # noqa: B008
) -> dict[str, bool]:
    if not deck_service.delete_deck(deck_id):
        raise HTTPException(status_code=404, detail="Deck not found")
    return {"ok": True}