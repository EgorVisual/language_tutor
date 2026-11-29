from http import HTTPStatus

from fastapi import Query, Depends, APIRouter, HTTPException
from core.dependecies.auth import get_current_user
from core.dependecies.exercises import get_exercise_session_service
from ai_language_tutor.domain.user import User
from ai_language_tutor.services.exercises.model import EXERCISE_SESSION_TYPES
from ai_language_tutor.services.exercises.service import ExerciseSessionService

from api.v1.scheme.exercises import (
    ExerciseSubmitRequest,
    ExerciseSubmitResponse,
    ExerciseSessionResponse,
    ExerciseCompleteResponse,
)


router = APIRouter(prefix="/decks")


@router.get("/{deck_id}/exercises/session", status_code=HTTPStatus.OK, response_model=ExerciseSessionResponse)
async def get_exercise_session(
    deck_id: int,
    session_type: str = Query(default="mixed", alias="type"),
    limit: int = Query(default=10, ge=1, le=50),
    current_user: User = Depends(get_current_user),  # noqa: B008
    exercise_service: ExerciseSessionService = Depends(get_exercise_session_service),  # noqa: B008
) -> ExerciseSessionResponse:
    if session_type not in EXERCISE_SESSION_TYPES:
        raise HTTPException(status_code=422, detail="Unknown exercise type")
    result = await exercise_service.build_session(
        current_user.id,
        deck_id,
        session_type,
        limit,
        current_user.support_language,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="Deck not found")
    return ExerciseSessionResponse(**result)


@router.post(
    "/{deck_id}/exercises/{session_id}/submit",
    status_code=HTTPStatus.OK,
    response_model=ExerciseSubmitResponse,
)
async def submit_exercise_answer(
    deck_id: int,
    session_id: str,
    body: ExerciseSubmitRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    exercise_service: ExerciseSessionService = Depends(get_exercise_session_service),  # noqa: B008
) -> ExerciseSubmitResponse:
    result = await exercise_service.check_answer(
        current_user.id,
        deck_id,
        body.task_id,
        body.answer,
        current_user.support_language,
    )
    if result is None:
        raise HTTPException(status_code=404, detail="Deck not found")
    return ExerciseSubmitResponse(**result)


@router.post(
    "/{deck_id}/exercises/{session_id}/complete",
    status_code=HTTPStatus.OK,
    response_model=ExerciseCompleteResponse,
)
async def complete_exercise_session(
    deck_id: int,
    session_id: str,
    current_user: User = Depends(get_current_user),  # noqa: B008
    exercise_service: ExerciseSessionService = Depends(get_exercise_session_service),  # noqa: B008
) -> ExerciseCompleteResponse:
    result = await exercise_service.complete_session(current_user.id, deck_id, session_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Deck not found")
    return ExerciseCompleteResponse(**result)
