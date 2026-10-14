from http import HTTPStatus

from fastapi import File, Form, Depends, APIRouter, UploadFile
from pydantic import BaseModel
from core.dependecies.auth import get_current_user
from core.dependecies.transcriber import get_transcriber
from ai_language_tutor.transcriber import Transcriber
from ai_language_tutor.domain.models.user import User


router = APIRouter(prefix="/transcriber")

def validate_json(model: type[BaseModel]):
    def wrapper(body: str = Form(...)):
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
    audio_file: UploadFile = File(),
    current_user: User = Depends(get_current_user),  # noqa: B008
    transcriber: Transcriber = Depends(get_transcriber),
) -> str:
    audio = await audio_file.read()
    transcription = transcriber.transcribe(audio)
    return transcription
