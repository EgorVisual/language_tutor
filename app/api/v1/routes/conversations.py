from http import HTTPStatus
from typing import Any

from fastapi import Depends, APIRouter, HTTPException
from pydantic import BaseModel
from core.dependecies.conversations import get_conversation_service
from ai_language_tutor.conversations import ConversationService


router = APIRouter(prefix="/conversations")


class RenameRequest(BaseModel):
    title: str


@router.get("/", status_code=HTTPStatus.OK)
async def list_conversations(
    conversation_service: ConversationService = Depends(get_conversation_service),  # noqa: B008
) -> list[dict[str, Any]]:
    return conversation_service.list_conversations()  # type: ignore[no-any-return]


@router.post("/", status_code=HTTPStatus.CREATED)
async def create_conversation(
    conversation_service: ConversationService = Depends(get_conversation_service),  # noqa: B008
) -> dict[str, Any]:
    return conversation_service.create_conversation()  # type: ignore[no-any-return]


@router.get("/{conv_id}", status_code=HTTPStatus.OK)
async def get_conversation(
    conv_id: str,
    conversation_service: ConversationService = Depends(get_conversation_service),  # noqa: B008
) -> dict[str, Any]:
    conv = conversation_service.get_conversation(conv_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    messages = conversation_service.get_messages(conv_id)
    conv["messages"] = messages
    return conv  # type: ignore[no-any-return]


@router.delete("/{conv_id}", status_code=HTTPStatus.OK)
async def delete_conversation(
    conv_id: str,
    conversation_service: ConversationService = Depends(get_conversation_service),  # noqa: B008
) -> dict[str, bool]:
    if not conversation_service.delete_conversation(conv_id):
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"ok": True}


@router.put("/{conv_id}", status_code=HTTPStatus.OK)
async def rename_conversation(
    conversation_id: str,
    body: RenameRequest,
    conversation_service: ConversationService = Depends(get_conversation_service),  # noqa: B008
) -> dict[str, bool]:
    conv = conversation_service.get_conversation(conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    conversation_service.rename_conversation(conversation_id, body.title)
    return {"ok": True}
