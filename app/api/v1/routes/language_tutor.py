from http import HTTPStatus
from typing import Any
from http.client import HTTPException
from collections.abc import Generator

from fastapi import Depends, APIRouter
from ai_language_tutor import AILanguageTutor
from fastapi.responses import StreamingResponse
from core.dependecies.conversations import get_conversation_service
from ai_language_tutor.conversations import ConversationService
from ai_language_tutor.response_parser import TutorResponseParser
from core.dependecies.ai_language_tutor import get_ai_language_tutor
from ai_language_tutor.chat_generator.schemes import ChatPayload

from api.v1.scheme import TutorChatResponse, TutorChatRequestPayload


router = APIRouter(prefix="/language_tutor")


def stream_chat(chat_completion: Any) -> Generator[str | Any, Any, None]:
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
    response_model=TutorChatResponse,
)
async def get_tutor_chat_by_text(
    request: TutorChatRequestPayload,
    language_tutor: AILanguageTutor = Depends(get_ai_language_tutor),  # noqa: B008
    conv_service: ConversationService = Depends(get_conversation_service),  # noqa: B008
) -> TutorChatResponse | StreamingResponse:
    conv_id = conv_service.ensure_conversation(request.conversation_id)

    chat_payload = ChatPayload(**request.model_dump())
    answer = language_tutor.generate_answer(chat_payload)

    if not answer:
        raise HTTPException("Возникла ошибка при обращении к модели, повторите ваш запрос позже")

    if request.streaming:
        return StreamingResponse(stream_chat(answer), media_type="text/event-stream")

    raw_text = answer.choices[0].message.content or ""
    parsed = TutorResponseParser().parse(raw_text)

    user_messages = [m for m in request.messages if m.role == "user"]
    if user_messages:
        conv_service.save_exchange(conv_id, user_messages[-1].content, raw_text)

    return TutorChatResponse(**parsed)
