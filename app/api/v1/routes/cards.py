from http import HTTPStatus
from typing import Any

from fastapi import Depends, APIRouter, HTTPException
from core.dependecies.cards import get_card_service
from ai_language_tutor.domain.difficulty import FOCUS_ANY, VALID_FOCUSES
from ai_language_tutor.services.cards.service import (
    CardService,
    DeckNotFoundError,
    CardAlreadyExistsError,
    TranslationUnavailableError,
)

from api.v1.scheme.cards import CreateCardRequest, ReviewCardRequest, TranslateCardResponse


router = APIRouter(prefix="/cards")


@router.get("/due", status_code=HTTPStatus.OK)
async def get_due_cards(
    deck_id: int,
    limit: int = 20,
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> list[dict[str, Any]]:
    bounded_limit = min(max(limit, 1), 100)
    return card_service.get_due(deck_id, bounded_limit)  # type: ignore[no-any-return]


@router.get("/session", status_code=HTTPStatus.OK)
async def get_session_cards(
    deck_id: int,
    limit: int = 20,
    new_pct: int = 10,
    learning_pct: int = 30,
    difficulty_focus: str = FOCUS_ANY,
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> list[dict[str, Any]]:
    bounded_limit = min(max(limit, 1), 50)
    bounded_new = min(max(new_pct, 0), 100)
    bounded_learning = min(max(learning_pct, 0), 100)
    if bounded_new + bounded_learning > 100:
        raise HTTPException(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY, detail="new_pct + learning_pct must be <= 100"
        )
    if difficulty_focus not in VALID_FOCUSES:
        raise HTTPException(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            detail="difficulty_focus must be one of any|hard|medium|low",
        )
    return card_service.build_session(  # type: ignore[no-any-return]
        deck_id, bounded_limit, bounded_new, bounded_learning, difficulty_focus
    )


@router.get("/stats", status_code=HTTPStatus.OK)
async def get_card_stats(
    deck_id: int | None = None,
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> dict[str, int]:
    return card_service.stats(deck_id)  # type: ignore[no-any-return]


@router.get("/", status_code=HTTPStatus.OK)
async def list_cards(
    deck_id: int | None = None,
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
        return card_service.create_card(  # type: ignore[no-any-return]
            front=body.front,
            back=body.back,
            deck_id=body.deck_id,
            example=body.example,
            transcription=body.transcription,
            difficulty=body.difficulty,
            part_of_speech=body.part_of_speech,
            translation=body.translation,
        )
    except CardAlreadyExistsError:
        raise HTTPException(status_code=409, detail="Card already exists")
    except DeckNotFoundError:
        raise HTTPException(status_code=404, detail="Deck not found")


@router.post("/{card_id}/translate", status_code=HTTPStatus.OK)
async def translate_card(
    card_id: int,
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> TranslateCardResponse:
    try:
        result = card_service.translate_card(card_id)
    except TranslationUnavailableError:
        raise HTTPException(status_code=502, detail="Translation failed")
    if result is None:
        raise HTTPException(status_code=404, detail="Card not found")
    return TranslateCardResponse(translation=result["translation"])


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
        result = card_service.update_card(
            card_id, body.front, body.back, body.example, body.transcription, body.difficulty,
            body.part_of_speech, body.translation,
        )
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