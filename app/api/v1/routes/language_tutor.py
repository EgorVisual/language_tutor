from http import HTTPStatus
from http.client import HTTPException

from fastapi import Depends, APIRouter
from ai_language_tutor import AILanguageTutor
from core.dependecies.ai_language_tutor import get_ai_language_tutor
from ai_language_tutor.chat_generator.schemes import ChatMessage, ChatPayload

from api.v1.scheme.tutor_chat import TutorChatRequestPayload


router = APIRouter()


@router.post(
    "/language_tutor/",
    status_code=HTTPStatus.OK,
    summary="Language Tutor chat generator",
    description="Get an answer to the question from tutor",
    response_model=ChatMessage,
)
async def get_tutor_chat(
    request: TutorChatRequestPayload,
    language_tutor: AILanguageTutor = Depends(get_ai_language_tutor),  # noqa: B008
) -> ChatMessage:
    chat_payload = ChatPayload(**request.model_dump())
    answer = language_tutor.generate_answer(chat_payload)

    if not answer:
        raise HTTPException("Возникла ошибка при обращении к модели, повторите ваш запрос позже")

    return answer
