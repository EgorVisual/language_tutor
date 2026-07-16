from http import HTTPStatus
from typing import Any, Union
from http.client import HTTPException
from collections.abc import Generator

from fastapi import Depends, APIRouter
from ai_language_tutor import AILanguageTutor
from fastapi.responses import StreamingResponse
from core.dependecies.ai_language_tutor import get_ai_language_tutor
from ai_language_tutor.chat_generator.schemes import ChatPayload

from api.v1.scheme import TutorChatRequestPayload


router = APIRouter(prefix="/language_tutor")


def stream_chat(chat_completion) -> Generator[str | Any, Any, None]:  # type:ignore
    for chunk in chat_completion:
        if chunk.choices[0].delta.content is not None:
            yield chunk.choices[0].delta.content
        else:
            yield ""


@router.post(
    "/",
    status_code=HTTPStatus.OK,
    summary="Language Tutor chat generator by text",
    description="Get an answer to the text question from tutor",
    response_model=str,
)
async def get_tutor_chat_by_text(
    request: TutorChatRequestPayload,
    language_tutor: AILanguageTutor = Depends(get_ai_language_tutor),  # noqa: B008
) -> Union[str, StreamingResponse]:
    chat_payload = ChatPayload(**request.model_dump())
    answer = language_tutor.generate_answer(chat_payload)

    if not answer:
        raise HTTPException("Возникла ошибка при обращении к модели, повторите ваш запрос позже")

    if request.streaming:
        return StreamingResponse(stream_chat(answer), media_type="text/event-stream")

    return answer.choices[0].message.content
