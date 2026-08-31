from http import HTTPStatus
from typing import Any

from fastapi import File, Depends, APIRouter, UploadFile, HTTPException
from core.dependecies.cards import get_card_service
from core.dependecies.decks import get_deck_service
from ai_language_tutor.services.cards.service import CardService
from ai_language_tutor.services.decks.service import DeckService

from api.v1.scheme.decks import DeckRequest, ApkgImportResponse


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


@router.post("/{deck_id}/import-apkg", status_code=HTTPStatus.OK, response_model=ApkgImportResponse)
async def import_apkg(
    deck_id: int,
    file: UploadFile = File(...),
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
            file_content=content,
            card_service=card_service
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