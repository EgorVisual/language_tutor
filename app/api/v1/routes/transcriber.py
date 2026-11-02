from http import HTTPStatus
from collections.abc import Callable

from fastapi import File, Form, Depends, APIRouter, UploadFile, HTTPException
from pydantic import BaseModel
from core.dependecies.auth import get_current_user
from core.dependecies.transcriber import get_transcriber
from ai_language_tutor.transcriber import Transcriber
from ai_language_tutor.domain.models.user import User
from ai_language_tutor.languages.registry import is_registered


router = APIRouter(prefix="/transcriber")


def validate_json(model: type[BaseModel]) -> Callable[..., BaseModel]:
    def wrapper(body: str = Form(...)) -> BaseModel:
        return model.parse_raw(body)

    return wrapper


@router.post(
    "/",
    status_code=HTTPStatus.OK,
    summary="Get transcribation by audio",
    description="Get transcribation by audio",
    response_model=str,
)
async def get_audio_transcribation(
    audio_file: UploadFile = File(),  # noqa: B008
    language: str | None = Form(None),
    current_user: User = Depends(get_current_user),  # noqa: B008
    transcriber: Transcriber = Depends(get_transcriber),  # noqa: B008
) -> str:
    if language is not None and not is_registered(language):
        raise HTTPException(status_code=422, detail="Unknown language code")
    audio = await audio_file.read()
    transcription = transcriber.transcribe(audio, language=language)
    return transcription  # type: ignore[no-any-return]
