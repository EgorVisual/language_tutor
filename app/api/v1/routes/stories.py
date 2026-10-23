from http import HTTPStatus
from typing import Any

from fastapi import Depends, APIRouter, HTTPException
from core.dependecies.auth import get_current_user
from core.dependecies.stories import get_story_service
from core.dependecies.translation import get_word_translator
from ai_language_tutor.domain.models.user import User
from ai_language_tutor.languages.registry import DEFAULT_LEARNING_LANGUAGE
from ai_language_tutor.services.cards.service import CardAlreadyExistsError
from ai_language_tutor.services.stories.service import (
    StoryService,
    StoryNotFoundError,
    StoryGenerationError,
    StoryDeckNotFoundError,
    StoryTranslationUnavailableError,
)
from ai_language_tutor.services.decks.translation.translator import WordTranslator

from api.v1.scheme.stories import (
    SaveCardRequest,
    TranslateRequest,
    TranslateResponse,
    GenerateStoryRequest,
)


router = APIRouter()


@router.post("/stories/", status_code=HTTPStatus.CREATED)
async def generate_story(
    body: GenerateStoryRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    story_service: StoryService = Depends(get_story_service),  # noqa: B008
) -> dict[str, Any]:
    try:
        return story_service.generate(  # type: ignore[no-any-return]
            body.deck_id,
            current_user.id,
            body.size,
            body.level,
            current_user.support_language,
            body.genre,
            body.genre_custom,
        )
    except StoryDeckNotFoundError:
        raise HTTPException(status_code=404, detail="Deck not found")
    except StoryGenerationError:
        raise HTTPException(status_code=502, detail="Story generation failed")


@router.get("/stories/", status_code=HTTPStatus.OK)
async def list_stories(
    deck_id: int,
    current_user: User = Depends(get_current_user),  # noqa: B008
    story_service: StoryService = Depends(get_story_service),  # noqa: B008
) -> list[dict[str, Any]]:
    try:
        return story_service.list_stories(deck_id, current_user.id)  # type: ignore[no-any-return]
    except StoryDeckNotFoundError:
        raise HTTPException(status_code=404, detail="Deck not found")


@router.get("/stories/{story_id}", status_code=HTTPStatus.OK)
async def get_story(
    story_id: str,
    current_user: User = Depends(get_current_user),  # noqa: B008
    story_service: StoryService = Depends(get_story_service),  # noqa: B008
) -> dict[str, Any]:
    story: dict[str, Any] | None = story_service.get_story(story_id, current_user.id)
    if story is None:
        raise HTTPException(status_code=404, detail="Story not found")
    return story


@router.delete("/stories/{story_id}", status_code=HTTPStatus.OK)
async def delete_story(
    story_id: str,
    current_user: User = Depends(get_current_user),  # noqa: B008
    story_service: StoryService = Depends(get_story_service),  # noqa: B008
) -> dict[str, bool]:
    if not story_service.delete_story(story_id, current_user.id):
        raise HTTPException(status_code=404, detail="Story not found")
    return {"ok": True}


@router.post("/stories/{story_id}/save-card", status_code=HTTPStatus.CREATED)
async def save_card_from_story(
    story_id: str,
    body: SaveCardRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    story_service: StoryService = Depends(get_story_service),  # noqa: B008
) -> dict[str, Any]:
    try:
        return story_service.save_card(  # type: ignore[no-any-return]
            story_id, current_user.id, body.front, body.sentence, current_user.support_language
        )
    except StoryNotFoundError:
        raise HTTPException(status_code=404, detail="Story not found")
    except CardAlreadyExistsError:
        raise HTTPException(status_code=409, detail="Card already exists")
    except StoryTranslationUnavailableError:
        raise HTTPException(status_code=502, detail="Translation failed")


@router.post("/translate/", status_code=HTTPStatus.OK)
async def translate_text(
    body: TranslateRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    translator: WordTranslator = Depends(get_word_translator),  # noqa: B008
) -> TranslateResponse:
    translated = translator.translate_batch(
        [(body.text, "")],
        source_language=body.language or DEFAULT_LEARNING_LANGUAGE,
        target_language=current_user.support_language,
    )
    if not translated:
        raise HTTPException(status_code=502, detail="Translation failed")
    return TranslateResponse(translation=translated[0].translation)
