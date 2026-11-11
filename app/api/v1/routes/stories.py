from http import HTTPStatus
from typing import Any

from fastapi import Depends, APIRouter, HTTPException
from core.dependecies.auth import get_current_user
from core.dependecies.stories import get_story_service
from core.dependecies.translation import get_word_translator
from ai_language_tutor.domain.user import User
from ai_language_tutor.languages.registry import DEFAULT_LEARNING_LANGUAGE
from ai_language_tutor.services.stories.service import (
    StoryService,
    StoryGenerationError,
    StoryDeckNotFoundError,
    StoryPresetNotFoundError,
    StoryQuizNotAvailableError,
    StoryPresetLanguageMismatchError,
)
from ai_language_tutor.services.decks.translation.translator import WordTranslator

from api.v1.scheme.stories import (
    TranslateRequest,
    QuizSubmitRequest,
    TranslateResponse,
    QuizSubmitResponse,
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
        return await story_service.generate(  # type: ignore[no-any-return]
            body.deck_id,
            current_user.id,
            body.size,
            body.level,
            current_user.support_language,
            body.genre,
            body.genre_custom,
            body.preset_id,
        )
    except StoryDeckNotFoundError:
        raise HTTPException(status_code=404, detail="Deck not found")
    except StoryPresetNotFoundError:
        raise HTTPException(status_code=404, detail="Preset not found")
    except StoryPresetLanguageMismatchError:
        raise HTTPException(status_code=422, detail="Preset language does not match deck language")
    except StoryGenerationError:
        raise HTTPException(status_code=502, detail="Story generation failed")


@router.get("/stories/", status_code=HTTPStatus.OK)
async def list_stories(
    deck_id: int,
    current_user: User = Depends(get_current_user),  # noqa: B008
    story_service: StoryService = Depends(get_story_service),  # noqa: B008
) -> list[dict[str, Any]]:
    try:
        return await story_service.list_stories(deck_id, current_user.id)  # type: ignore[no-any-return]
    except StoryDeckNotFoundError:
        raise HTTPException(status_code=404, detail="Deck not found")


@router.get("/stories/{story_id}", status_code=HTTPStatus.OK)
async def get_story(
    story_id: str,
    current_user: User = Depends(get_current_user),  # noqa: B008
    story_service: StoryService = Depends(get_story_service),  # noqa: B008
) -> dict[str, Any]:
    story: dict[str, Any] | None = await story_service.get_story(story_id, current_user.id)
    if story is None:
        raise HTTPException(status_code=404, detail="Story not found")
    return story


@router.post("/stories/{story_id}/complete", status_code=HTTPStatus.OK)
async def complete_story(
    story_id: str,
    current_user: User = Depends(get_current_user),  # noqa: B008
    story_service: StoryService = Depends(get_story_service),  # noqa: B008
) -> dict[str, Any]:
    result: dict[str, Any] | None = await story_service.complete_story(story_id, current_user.id)
    if result is None:
        raise HTTPException(status_code=404, detail="Story not found")
    return result


@router.post("/stories/{story_id}/quiz/submit", status_code=HTTPStatus.OK)
async def submit_quiz(
    story_id: str,
    body: QuizSubmitRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    story_service: StoryService = Depends(get_story_service),  # noqa: B008
) -> QuizSubmitResponse:
    try:
        result = await story_service.submit_quiz(
            story_id,
            current_user.id,
            [{"question_index": answer.question_index, "option_index": answer.option_index} for answer in body.answers],
        )
    except StoryQuizNotAvailableError:
        raise HTTPException(status_code=422, detail="Story has no quiz")
    if result is None:
        raise HTTPException(status_code=404, detail="Story not found")
    return QuizSubmitResponse(**result)


@router.delete("/stories/{story_id}", status_code=HTTPStatus.OK)
async def delete_story(
    story_id: str,
    current_user: User = Depends(get_current_user),  # noqa: B008
    story_service: StoryService = Depends(get_story_service),  # noqa: B008
) -> dict[str, bool]:
    if not await story_service.delete_story(story_id, current_user.id):
        raise HTTPException(status_code=404, detail="Story not found")
    return {"ok": True}


@router.post("/translate/", status_code=HTTPStatus.OK)
async def translate_text(
    body: TranslateRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    translator: WordTranslator = Depends(get_word_translator),  # noqa: B008
) -> TranslateResponse:
    translated = await translator.translate_batch(
        [(body.text, "")],
        source_language=body.language or DEFAULT_LEARNING_LANGUAGE,
        target_language=current_user.support_language,
    )
    if not translated:
        raise HTTPException(status_code=502, detail="Translation failed")
    return TranslateResponse(translation=translated[0].translation)
