from http import HTTPStatus
import json
from typing import Any
from http.client import HTTPException
from collections.abc import AsyncGenerator

import anyio
from fastapi import Depends, APIRouter
from ai_language_tutor import AILanguageTutor
from fastapi.responses import StreamingResponse
from core.dependecies.auth import get_current_user
from core.dependecies.cards import get_card_service
from ai_language_tutor.domain.user import User
from core.dependecies.conversations import get_conversation_service
from ai_language_tutor.response_parser import TutorResponseParser
from core.dependecies.ai_language_tutor import get_ai_language_tutor
from ai_language_tutor.languages.registry import DEFAULT_LEARNING_LANGUAGE
from ai_language_tutor.chat_generator.schemes import ChatPayload
from ai_language_tutor.services.cards.service import CardService
from ai_language_tutor.services.conversations.service import ConversationService
from ai_language_tutor.prompts.language_tutor.profiles import (
    DEFAULT_PROFILE,
    build_profile_prompt,
)

from api.v1.scheme import TutorChatResponse, TutorChatRequestPayload


router = APIRouter(prefix="/language_tutor")


async def stream_chat(
    chat_completion: Any,
    conv_id: str,
    user_id: str,
    user_content: str,
    conv_service: ConversationService,
    card_service: CardService,
    deck_id: int | None,
    language: str,
    support_language: str,
) -> AsyncGenerator[str, None]:
    raw_parts: list[str] = []
    async for chunk in chat_completion:
        delta_content = chunk.choices[0].delta.content
        if delta_content is not None:
            raw_parts.append(delta_content)
            yield f"data: {json.dumps({'content': delta_content}, ensure_ascii=False)}\n\n"
    raw_text = "".join(raw_parts)
    await anyio.to_thread.run_sync(conv_service.save_exchange, conv_id, user_id, user_content, raw_text)
    await anyio.to_thread.run_sync(
        card_service.collect_from_exchange,
        raw_text,
        user_id,
        deck_id,
        language,
        support_language,
    )
    yield "data: [DONE]\n\n"


@router.post(
    "/",
    status_code=HTTPStatus.OK,
    summary="Language Tutor chat generator by text",
    description="Get an answer to the text question from tutor",
    response_model=TutorChatResponse,
)
async def get_tutor_chat_by_text(
    request: TutorChatRequestPayload,
    current_user: User = Depends(get_current_user),  # noqa: B008
    language_tutor: AILanguageTutor = Depends(get_ai_language_tutor),  # noqa: B008
    conv_service: ConversationService = Depends(get_conversation_service),  # noqa: B008
    card_service: CardService = Depends(get_card_service),  # noqa: B008
) -> TutorChatResponse | StreamingResponse:
    conv_id = await anyio.to_thread.run_sync(
        conv_service.ensure_conversation,
        request.conversation_id,
        current_user.id,
        request.language or DEFAULT_LEARNING_LANGUAGE,
    )

    conv = await anyio.to_thread.run_sync(conv_service.get_conversation, conv_id, current_user.id) or {}
    profile_key = conv.get("profile") or DEFAULT_PROFILE
    language = conv.get("language") or DEFAULT_LEARNING_LANGUAGE
    deck_id = conv.get("deck_id")
    prompt_text = build_profile_prompt(profile_key, language, current_user.support_language)

    chat_payload = ChatPayload(**request.model_dump())
    answer = await language_tutor.generate_answer(chat_payload, prompt_text)

    if not answer:
        raise HTTPException("Возникла ошибка при обращении к модели, повторите ваш запрос позже")

    if request.streaming:
        user_messages = [m for m in request.messages if m.role == "user"]
        user_content = user_messages[-1].content if user_messages else ""
        return StreamingResponse(
            stream_chat(
                answer,
                conv_id,
                current_user.id,
                user_content,
                conv_service,
                card_service,
                deck_id,
                language,
                current_user.support_language,
            ),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    raw_text = answer.choices[0].message.content or ""
    parsed = TutorResponseParser().parse(raw_text)

    user_messages = [m for m in request.messages if m.role == "user"]
    if user_messages:
        await anyio.to_thread.run_sync(
            conv_service.save_exchange,
            conv_id,
            current_user.id,
            user_messages[-1].content,
            raw_text,
        )
    await anyio.to_thread.run_sync(
        card_service.collect_from_exchange,
        raw_text,
        current_user.id,
        deck_id,
        language,
        current_user.support_language,
    )

    return TutorChatResponse(**parsed)
