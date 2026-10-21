from http import HTTPStatus
import json
from typing import Any
from urllib.parse import quote

from fastapi import File, Depends, Response, APIRouter, UploadFile, HTTPException
from core.dependecies.auth import get_current_user
from core.dependecies.cards import get_card_service
from core.dependecies.decks import get_deck_service, get_daily_goal_service, get_deck_processing_service
from ai_language_tutor.domain.models.user import User
from ai_language_tutor.services.cards.service import (
    CardService,
    DeckNotFoundError as CardDeckNotFoundError,
)
from ai_language_tutor.services.decks.service import (
    DeckService,
    DeckNotEmptyError,
    DeckNotFoundError as DeckServiceNotFoundError,
    UnknownLanguageError,
)
from ai_language_tutor.services.decks.daily_goal.service import DailyGoalService
from ai_language_tutor.services.decks.processing.service import DeckProcessingService

from api.v1.scheme.decks import (
    DeckRequest,
    DailyGoalRequest,
    DailyGoalResponse,
    DeckExportRequest,
    TxtImportResponse,
    ApkgImportResponse,
    DeckImportResponse,
    ProcessDeckRequest,
    DeckLanguageRequest,
    ProcessDeckResponse,
)


router = APIRouter(prefix="/decks")


@router.get("/", status_code=HTTPStatus.OK)
async def list_decks(
    current_user: User = Depends(get_current_user),  # noqa: B008
    deck_service: DeckService = Depends(get_deck_service),  # noqa: B008
) -> list[dict[str, Any]]:
    return deck_service.list_decks(current_user.id)  # type: ignore[no-any-return]


@router.post("/", status_code=HTTPStatus.CREATED)
async def create_deck(
    body: DeckRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    deck_service: DeckService = Depends(get_deck_service),  # noqa: B008
) -> dict[str, Any]:
    return deck_service.create_deck(current_user.id, body.name, body.language)  # type: ignore[no-any-return]


@router.patch("/{deck_id}", status_code=HTTPStatus.OK)
async def update_deck_language(
    deck_id: int,
    body: DeckLanguageRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    deck_service: DeckService = Depends(get_deck_service),  # noqa: B008
) -> dict[str, Any]:
    try:
        return deck_service.update_language(deck_id, current_user.id, body.language)  # type: ignore[no-any-return]
    except DeckServiceNotFoundError:
        raise HTTPException(status_code=404, detail="Deck not found")
    except DeckNotEmptyError:
        raise HTTPException(status_code=409, detail="Deck is not empty")
    except UnknownLanguageError:
        raise HTTPException(status_code=422, detail="Unknown language code")


@router.put("/{deck_id}", status_code=HTTPStatus.OK)
async def rename_deck(
    deck_id: int,
    body: DeckRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    deck_service: DeckService = Depends(get_deck_service),  # noqa: B008
) -> dict[str, Any]:
    if not deck_service.rename_deck(deck_id, current_user.id, body.name):
        raise HTTPException(status_code=404, detail="Deck not found")
    return {"ok": True}


@router.delete("/{deck_id}", status_code=HTTPStatus.OK)
async def delete_deck(
    deck_id: int,
    current_user: User = Depends(get_current_user),  # noqa: B008
    deck_service: DeckService = Depends(get_deck_service),  # noqa: B008
) -> dict[str, bool]:
    if not deck_service.delete_deck(deck_id, current_user.id):
        raise HTTPException(status_code=404, detail="Deck not found")
    return {"ok": True}


@router.get("/{deck_id}/daily-goal", status_code=HTTPStatus.OK, response_model=DailyGoalResponse)
async def get_daily_goal(
    deck_id: int,
    current_user: User = Depends(get_current_user),  # noqa: B008
    daily_goal_service: DailyGoalService = Depends(get_daily_goal_service),  # noqa: B008
) -> DailyGoalResponse:
    progress = daily_goal_service.get_progress(deck_id, current_user.id)
    if progress is None:
        raise HTTPException(status_code=404, detail="Deck not found")
    return DailyGoalResponse(**progress)


@router.put("/{deck_id}/daily-goal", status_code=HTTPStatus.OK, response_model=DailyGoalResponse)
async def set_daily_goal(
    deck_id: int,
    body: DailyGoalRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    daily_goal_service: DailyGoalService = Depends(get_daily_goal_service),  # noqa: B008
) -> DailyGoalResponse:
    progress = daily_goal_service.set_goal(deck_id, current_user.id, body.daily_goal)
    if progress is None:
        raise HTTPException(status_code=404, detail="Deck not found")
    return DailyGoalResponse(**progress)


@router.post("/{deck_id}/process", status_code=HTTPStatus.OK, response_model=ProcessDeckResponse)
async def process_deck(
    deck_id: int,
    body: ProcessDeckRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    processing_service: DeckProcessingService = Depends(get_deck_processing_service),  # noqa: B008
) -> ProcessDeckResponse:
    try:
        result = processing_service.process_deck(
            deck_id,
            current_user.id,
            operations=list(body.operations),
            overwrite_all=body.overwrite_all,
            limit=body.limit,
            support_language=current_user.support_language,
        )
    except CardDeckNotFoundError:
        raise HTTPException(status_code=404, detail="Deck not found")
    return ProcessDeckResponse(**result)


@router.post("/{deck_id}/import-apkg", status_code=HTTPStatus.OK, response_model=ApkgImportResponse)
async def import_apkg(
    deck_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),  # noqa: B008
    deck_service: DeckService = Depends(get_deck_service),  # noqa: B008
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> ApkgImportResponse:
    """Import cards from APKG file into specified deck."""
    # Validate file extension
    if not file.filename or not file.filename.lower().endswith(".apkg"):
        raise HTTPException(
            status_code=400,
            detail="File must be an APKG file (.apkg extension)"
        )

    try:
        # Read file content with size limit
        max_size = 250 * 1024 * 1024  # 250MB
        content = await file.read()
        
        # Check file size before processing
        if len(content) > max_size:
            raise HTTPException(
                status_code=400,
                detail="File size exceeds maximum limit of 250MB"
            )
        
        # Validate basic ZIP structure
        import io
        import zipfile
        try:
            zipfile.ZipFile(io.BytesIO(content))
        except zipfile.BadZipFile:
            raise HTTPException(
                status_code=400,
                detail="File is not a valid ZIP archive"
            )
        
        # Import APKG
        result = deck_service.import_apkg(
            deck_id=deck_id,
            user_id=current_user.id,
            file_content=content,
            card_service=card_service,
            support_language=current_user.support_language,
        )
        
        return ApkgImportResponse(**result)
        
    except HTTPException:
        raise  # Re-raise HTTP exceptions
    except ValueError as e:
        # Handle validation errors from DeckService
        if "Deck with id" in str(e):
            raise HTTPException(status_code=404, detail=str(e))
        elif "exceeds maximum size" in str(e):
            raise HTTPException(status_code=400, detail=str(e))
        elif "Not a valid Anki APKG file" in str(e):
            raise HTTPException(status_code=400, detail=str(e))
        elif "Invalid ZIP archive" in str(e):
            raise HTTPException(status_code=400, detail=str(e))
        else:
            raise HTTPException(status_code=400, detail=f"Validation error: {e!s}")
    except zipfile.BadZipFile:
        raise HTTPException(
            status_code=400,
            detail="File is not a valid ZIP archive"
        )
    except Exception as e:
        # Log unexpected errors (in production would use proper logging)
        import traceback
        print(f"Unexpected error during APKG import: {e!s}")
        print(traceback.format_exc())
        
        raise HTTPException(
            status_code=500,
            detail="Internal server error during file import"
        )


@router.post("/{deck_id}/import-txt", status_code=HTTPStatus.OK, response_model=TxtImportResponse)
async def import_txt(
    deck_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),  # noqa: B008
    deck_service: DeckService = Depends(get_deck_service),  # noqa: B008
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> TxtImportResponse:
    if not file.filename or not file.filename.lower().endswith(".txt"):
        raise HTTPException(
            status_code=400,
            detail="File must be a TXT file (.txt extension)"
        )

    try:
        max_size = 50 * 1024 * 1024
        content = await file.read()

        if len(content) > max_size:
            raise HTTPException(
                status_code=400,
                detail="File size exceeds maximum limit of 50MB"
            )

        text_preview = content[:2000].decode("utf-8", errors="ignore")
        if "#separator:" not in text_preview:
            raise HTTPException(
                status_code=400,
                detail="Invalid TXT file: missing #separator directive"
            )

        result = deck_service.import_txt(
            deck_id=deck_id,
            user_id=current_user.id,
            file_content=content,
            card_service=card_service,
            support_language=current_user.support_language,
        )

        return TxtImportResponse(**result)

    except HTTPException:
        raise
    except ValueError as e:
        if "Deck with id" in str(e):
            raise HTTPException(status_code=404, detail=str(e))
        elif "exceeds maximum size" in str(e):
            raise HTTPException(status_code=400, detail=str(e))
        elif "missing #separator" in str(e):
            raise HTTPException(status_code=400, detail=str(e))
        else:
            raise HTTPException(status_code=400, detail=f"Validation error: {e!s}")
    except Exception as e:
        import traceback
        print(f"Unexpected error during TXT import: {e!s}")
        print(traceback.format_exc())
        raise HTTPException(
            status_code=500,
            detail="Internal server error during file import"
        )


@router.post("/{deck_id}/export", status_code=HTTPStatus.OK)
async def export_deck(
    deck_id: int,
    body: DeckExportRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    deck_service: DeckService = Depends(get_deck_service),  # noqa: B008
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> Response:
    """Export a deck to a native .deck.json file."""
    try:
        filename, payload = deck_service.export_deck(
            deck_id=deck_id,
            user_id=current_user.id,
            fields=list(body.fields),
            card_service=card_service,
            support_language=current_user.support_language,
        )
    except ValueError as e:
        if "Deck with id" in str(e):
            raise HTTPException(status_code=404, detail=str(e))
        raise HTTPException(status_code=400, detail=f"Validation error: {e!s}")

    content = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
    ascii_filename = filename.encode("ascii", "ignore").decode("ascii") or "deck.deck.json"
    disposition = (
        f'attachment; filename="{ascii_filename}"; '
        f"filename*=UTF-8''{quote(filename)}"
    )
    return Response(
        content=content,
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": disposition},
    )


@router.post("/{deck_id}/import-deck", status_code=HTTPStatus.OK, response_model=DeckImportResponse)
async def import_deck(
    deck_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),  # noqa: B008
    deck_service: DeckService = Depends(get_deck_service),  # noqa: B008
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> DeckImportResponse:
    """Import cards from a native .deck.json file into specified deck."""
    if not file.filename or not file.filename.lower().endswith(".deck.json"):
        raise HTTPException(
            status_code=400,
            detail="File must be a deck file (.deck.json extension)"
        )

    try:
        max_size = 50 * 1024 * 1024
        content = await file.read()

        if len(content) > max_size:
            raise HTTPException(
                status_code=400,
                detail="File size exceeds maximum limit of 50MB"
            )

        result = deck_service.import_deck_file(
            deck_id=deck_id,
            user_id=current_user.id,
            file_content=content,
            card_service=card_service,
            support_language=current_user.support_language,
        )

        return DeckImportResponse(**result)

    except HTTPException:
        raise
    except ValueError as e:
        if "Deck with id" in str(e):
            raise HTTPException(status_code=404, detail=str(e))
        if "exceeds maximum size" in str(e):
            raise HTTPException(status_code=400, detail=str(e))
        raise HTTPException(status_code=400, detail=f"Invalid deck file: {e!s}")
    except Exception as e:
        import traceback
        print(f"Unexpected error during deck file import: {e!s}")
        print(traceback.format_exc())
        raise HTTPException(
            status_code=500,
            detail="Internal server error during file import"
        )