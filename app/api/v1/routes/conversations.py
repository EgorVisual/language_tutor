from http import HTTPStatus
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from ai_language_tutor.conversations import ConversationStorage


router = APIRouter(prefix="/conversations")

storage = ConversationStorage()


class RenameRequest(BaseModel):
    title: str


@router.get("/", status_code=HTTPStatus.OK)
async def list_conversations() -> list[dict[str, Any]]:
    return storage.list_conversations()  # type: ignore[no-any-return]


@router.post("/", status_code=HTTPStatus.CREATED)
async def create_conversation() -> dict[str, Any]:
    return storage.create_conversation()  # type: ignore[no-any-return]


@router.get("/{conv_id}", status_code=HTTPStatus.OK)
async def get_conversation(conv_id: str) -> dict[str, Any]:
    conv = storage.get_conversation(conv_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    messages = storage.get_messages(conv_id)
    conv["messages"] = messages
    return conv  # type: ignore[no-any-return]


@router.delete("/{conv_id}", status_code=HTTPStatus.OK)
async def delete_conversation(conv_id: str) -> dict[str, bool]:
    if not storage.delete_conversation(conv_id):
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"ok": True}


@router.put("/{conv_id}", status_code=HTTPStatus.OK)
async def rename_conversation(conv_id: str, body: RenameRequest) -> dict[str, bool]:
    conv = storage.get_conversation(conv_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    storage.update_title(conv_id, body.title)
    return {"ok": True}
