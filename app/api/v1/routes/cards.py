from http import HTTPStatus
from typing import Any

from fastapi import Depends, Response, APIRouter, HTTPException
from core.dependecies.auth import get_current_user
from core.dependecies.cards import get_card_service
from ai_language_tutor.domain.user import User
from ai_language_tutor.services.cards.service import (
    CardService,
    DeckNotFoundError,
    CardAlreadyExistsError,
    TranslationUnavailableError,
)
from ai_language_tutor.services.cards.utils.card_status import CardStatus

from api.v1.scheme.cards import (
    CreateCardRequest,
    ReviewCardRequest,
    TranslateCardResponse,
    CreateCardFromSelectionRequest,
)


router = APIRouter(prefix="/cards")


@router.get("/due", status_code=HTTPStatus.OK)
async def get_due_cards(
    deck_id: int,
    limit: int = 20,
    current_user: User = Depends(get_current_user),  # noqa: B008
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> list[dict[str, Any]]:
    bounded_limit = min(max(limit, 1), 100)
    try:
        return await card_service.get_due(  # type: ignore[no-any-return]
            deck_id,
            current_user.id,
            bounded_limit,
            support_language=current_user.support_language,
        )
    except DeckNotFoundError:
        raise HTTPException(status_code=404, detail="Deck not found")


@router.get("/session", status_code=HTTPStatus.OK)
async def get_session_cards(
    deck_id: int,
    limit: int = 20,
    new_pct: int = 20,
    current_user: User = Depends(get_current_user),  # noqa: B008
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> list[dict[str, Any]]:
    bounded_limit = min(max(limit, 1), 50)
    bounded_new = min(max(new_pct, 0), 100)
    try:
        return await card_service.build_session(  # type: ignore[no-any-return]
            deck_id,
            current_user.id,
            bounded_limit,
            bounded_new,
            support_language=current_user.support_language,
        )
    except DeckNotFoundError:
        raise HTTPException(status_code=404, detail="Deck not found")


@router.get("/stats", status_code=HTTPStatus.OK)
async def get_card_stats(
    deck_id: int | None = None,
    current_user: User = Depends(get_current_user),  # noqa: B008
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> dict[str, int]:
    try:
        return await card_service.stats(current_user.id, deck_id)  # type: ignore[no-any-return]
    except DeckNotFoundError:
        raise HTTPException(status_code=404, detail="Deck not found")


@router.get("/", status_code=HTTPStatus.OK)
async def list_cards(
    deck_id: int | None = None,
    status: str | None = None,
    drafts_only: bool = False,
    current_user: User = Depends(get_current_user),  # noqa: B008
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> list[dict[str, Any]]:
    parsed_status: CardStatus | None = None
    if status is not None:
        try:
            parsed_status = CardStatus(status)
        except ValueError:
            raise HTTPException(
                status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
                detail="status must be one of new|learning|waiting",
            )
    try:
        return await card_service.list_cards(  # type: ignore[no-any-return]
            current_user.id,
            deck_id,
            support_language=current_user.support_language,
            status=parsed_status,
            drafts_only=drafts_only,
        )
    except DeckNotFoundError:
        raise HTTPException(status_code=404, detail="Deck not found")


@router.post("/", status_code=HTTPStatus.CREATED)
async def create_card(
    body: CreateCardRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> dict[str, Any]:
    if body.deck_id is None:
        raise HTTPException(status_code=422, detail="deck_id is required")
    try:
        return await card_service.create_card(  # type: ignore[no-any-return]
            front=body.front,
            back=body.back,
            deck_id=body.deck_id,
            example=body.example,
            transcription=body.transcription,
            part_of_speech=body.part_of_speech,
            translation=body.translation,
            user_id=current_user.id,
            support_language=current_user.support_language,
            is_draft=body.is_draft,
        )
    except CardAlreadyExistsError:
        raise HTTPException(status_code=409, detail="Card already exists")
    except DeckNotFoundError:
        raise HTTPException(status_code=404, detail="Deck not found")


@router.post("/from-selection", status_code=HTTPStatus.CREATED)
async def create_card_from_selection(
    body: CreateCardFromSelectionRequest,
    response: Response,
    current_user: User = Depends(get_current_user),  # noqa: B008
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> dict[str, Any]:
    try:
        result, created = await card_service.create_card_from_selection(
            front=body.front,
            deck_id=body.deck_id,
            sentence=body.sentence,
            value=body.value,
            translation=body.translation,
            user_id=current_user.id,
            support_language=current_user.support_language,
        )
    except DeckNotFoundError:
        raise HTTPException(status_code=404, detail="Deck not found")
    if not created:
        response.status_code = HTTPStatus.OK
    return result  # type: ignore[no-any-return]


@router.post("/{card_id}/translate", status_code=HTTPStatus.OK)
async def translate_card(
    card_id: int,
    current_user: User = Depends(get_current_user),  # noqa: B008
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> TranslateCardResponse:
    try:
        result = await card_service.translate_card(
            card_id, current_user.id, support_language=current_user.support_language
        )
    except TranslationUnavailableError:
        raise HTTPException(status_code=502, detail="Translation failed")
    if result is None:
        raise HTTPException(status_code=404, detail="Card not found")
    return TranslateCardResponse(translation=result["translation"])


@router.post("/{card_id}/promote", status_code=HTTPStatus.OK)
async def promote_card(
    card_id: int,
    current_user: User = Depends(get_current_user),  # noqa: B008
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> dict[str, Any]:
    result = await card_service.promote_card(card_id, current_user.id, support_language=current_user.support_language)
    if result is None:
        raise HTTPException(status_code=404, detail="Card not found")
    return result  # type: ignore[no-any-return]


@router.post("/{card_id}/review", status_code=HTTPStatus.OK)
async def review_card(
    card_id: int,
    body: ReviewCardRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> dict[str, Any]:
    result = await card_service.review_card(card_id, current_user.id, body.grade)
    if result is None:
        raise HTTPException(status_code=404, detail="Card not found")
    return result  # type: ignore[no-any-return]


@router.put("/{card_id}", status_code=HTTPStatus.OK)
async def update_card(
    card_id: int,
    body: CreateCardRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> dict[str, Any]:
    try:
        result = await card_service.update_card(
            card_id,
            body.front,
            body.back,
            current_user.id,
            example=body.example,
            transcription=body.transcription,
            part_of_speech=body.part_of_speech,
            translation=body.translation,
            support_language=current_user.support_language,
        )
    except CardAlreadyExistsError:
        raise HTTPException(status_code=409, detail="Card already exists")
    if result is None:
        raise HTTPException(status_code=404, detail="Card not found")
    return result  # type: ignore[no-any-return]


@router.delete("/{card_id}", status_code=HTTPStatus.OK)
async def delete_card(
    card_id: int,
    current_user: User = Depends(get_current_user),  # noqa: B008
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> dict[str, bool]:
    if not await card_service.delete_card(card_id, current_user.id):
        raise HTTPException(status_code=404, detail="Card not found")
    return {"ok": True}
