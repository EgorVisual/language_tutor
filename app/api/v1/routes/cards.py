from http import HTTPStatus
from typing import Any, Optional

from fastapi import Depends, APIRouter, HTTPException
from core.dependecies.cards import get_card_service
from ai_language_tutor.cards import CardService
from ai_language_tutor.cards.service import DeckNotFoundError, CardAlreadyExistsError

from api.v1.scheme.cards import CreateCardRequest, ReviewCardRequest


router = APIRouter(prefix="/cards")


@router.get("/due", status_code=HTTPStatus.OK)
async def get_due_cards(
    deck_id: int,
    limit: int = 20,
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> list[dict[str, Any]]:
    bounded_limit = min(max(limit, 1), 100)
    return card_service.get_due(deck_id, bounded_limit)  # type: ignore[no-any-return]


@router.get("/stats", status_code=HTTPStatus.OK)
async def get_card_stats(
    deck_id: Optional[int] = None,
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> dict[str, int]:
    return card_service.stats(deck_id)  # type: ignore[no-any-return]


@router.get("/", status_code=HTTPStatus.OK)
async def list_cards(
    deck_id: Optional[int] = None,
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> list[dict[str, Any]]:
    return card_service.list_cards(deck_id)  # type: ignore[no-any-return]


@router.post("/", status_code=HTTPStatus.CREATED)
async def create_card(
    body: CreateCardRequest,
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> dict[str, Any]:
    if body.deck_id is None:
        raise HTTPException(status_code=422, detail="deck_id is required")
    try:
        return card_service.create_card(body.front, body.back, body.deck_id, body.example)  # type: ignore[no-any-return]
    except CardAlreadyExistsError:
        raise HTTPException(status_code=409, detail="Card already exists")
    except DeckNotFoundError:
        raise HTTPException(status_code=404, detail="Deck not found")


@router.post("/{card_id}/review", status_code=HTTPStatus.OK)
async def review_card(
    card_id: int,
    body: ReviewCardRequest,
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> dict[str, Any]:
    result = card_service.review_card(card_id, body.grade)
    if result is None:
        raise HTTPException(status_code=404, detail="Card not found")
    return result  # type: ignore[no-any-return]


@router.put("/{card_id}", status_code=HTTPStatus.OK)
async def update_card(
    card_id: int,
    body: CreateCardRequest,
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> dict[str, Any]:
    try:
        result = card_service.update_card(card_id, body.front, body.back, body.example)
    except CardAlreadyExistsError:
        raise HTTPException(status_code=409, detail="Card already exists")
    if result is None:
        raise HTTPException(status_code=404, detail="Card not found")
    return result  # type: ignore[no-any-return]


@router.delete("/{card_id}", status_code=HTTPStatus.OK)
async def delete_card(
    card_id: int,
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> dict[str, bool]:
    if not card_service.delete_card(card_id):
        raise HTTPException(status_code=404, detail="Card not found")
    return {"ok": True}