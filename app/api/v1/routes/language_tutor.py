from http import HTTPStatus
from typing import Any, Union, Optional
from http.client import HTTPException
from collections.abc import Generator

from fastapi import Depends, APIRouter
from ai_language_tutor import AILanguageTutor
from fastapi.responses import StreamingResponse
from ai_language_tutor.conversations import ConversationStorage
from core.dependecies.ai_language_tutor import get_ai_language_tutor
from ai_language_tutor.chat_generator.schemes import ChatPayload

from api.v1.scheme import TutorChatRequestPayload


router = APIRouter(prefix="/language_tutor")

storage = ConversationStorage()


def stream_chat(chat_completion: Any) -> Generator[str | Any, Any, None]:
    for chunk in chat_completion:
        if chunk.choices[0].delta.content is not None:
            yield chunk.choices[0].delta.content
        else:
            yield ""


def _ensure_conversation(conv_id: Optional[str], messages: list) -> str:
    if conv_id and storage.get_conversation(conv_id):
        return conv_id
    conv = storage.create_conversation()
    return conv["id"]  # type: ignore[no-any-return]


def _save_messages(conv_id: str, user_content: str, assistant_content: str) -> None:
    conv = storage.get_conversation(conv_id)
    if conv and not conv["title"]:
        title = user_content[:60].strip()
        storage.update_title(conv_id, title)
    storage.add_message(conv_id, "user", user_content)
    storage.add_message(conv_id, "assistant", assistant_content)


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
    conv_id = _ensure_conversation(request.conversation_id, request.messages)

    chat_payload = ChatPayload(**request.model_dump())
    answer = language_tutor.generate_answer(chat_payload)

    if not answer:
        raise HTTPException("Возникла ошибка при обращении к модели, повторите ваш запрос позже")

    if request.streaming:
        return StreamingResponse(stream_chat(answer), media_type="text/event-stream")

    response_text = answer.choices[0].message.content or ""

    user_messages = [m for m in request.messages if m.role == "user"]
    if user_messages:
        _save_messages(conv_id, user_messages[-1].content, response_text)

    return response_text
