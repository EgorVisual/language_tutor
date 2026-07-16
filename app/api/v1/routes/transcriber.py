from http import HTTPStatus
from typing import Type

from fastapi import File, Form, Depends, APIRouter, UploadFile
from pydantic import BaseModel
from core.dependecies.transcriber import get_transcriber
from ai_language_tutor.transcriber import Transcriber


router = APIRouter(prefix="/transcriber")

def validate_json(model: Type[BaseModel]):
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
    transcriber: Transcriber = Depends(get_transcriber),
) -> str:
    audio = await audio_file.read()
    transcription = transcriber.transcribe(audio)
    return transcription
