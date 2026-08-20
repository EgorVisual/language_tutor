from http import HTTPStatus
from typing import Any, Optional

from fastapi import Depends, APIRouter, HTTPException
from pydantic import BaseModel
from core.dependecies.conversations import get_conversation_service
from ai_language_tutor.services.conversations.service import ConversationService
from ai_language_tutor.prompts.language_tutor.profiles import PROFILES, DEFAULT_PROFILE


router = APIRouter(prefix="/conversations")


class CreateConversationRequest(BaseModel):
    profile: str = DEFAULT_PROFILE
    blur_enabled: bool = False
    pronunciation_enabled: bool = True


class UpdateSettingsRequest(BaseModel):
    blur_enabled: Optional[bool] = None
    pronunciation_enabled: Optional[bool] = None


class RenameRequest(BaseModel):
    title: str


@router.get("/profiles", status_code=HTTPStatus.OK)
async def list_profiles() -> list[dict[str, str]]:
    return [
        {"key": key, "title": meta["title"], "description": meta["description"]}
        for key, meta in PROFILES.items()
    ]


@router.get("/", status_code=HTTPStatus.OK)
async def list_conversations(
    conversation_service: ConversationService = Depends(get_conversation_service),  # noqa: B008
) -> list[dict[str, Any]]:
    return conversation_service.list_conversations()  # type: ignore[no-any-return]


@router.post("/", status_code=HTTPStatus.CREATED)
async def create_conversation(
    body: Optional[CreateConversationRequest] = None,
    conversation_service: ConversationService = Depends(get_conversation_service),  # noqa: B008
) -> dict[str, Any]:
    if body is not None and body.profile not in PROFILES:
        raise HTTPException(status_code=400, detail="Unknown profile")
    request = body or CreateConversationRequest()
    return conversation_service.create_conversation(  # type: ignore[no-any-return]
        profile=request.profile,
        blur_enabled=request.blur_enabled,
        pronunciation_enabled=request.pronunciation_enabled,
    )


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
    conv_id: str,
    body: RenameRequest,
    conversation_service: ConversationService = Depends(get_conversation_service),  # noqa: B008
) -> dict[str, bool]:
    conv = conversation_service.get_conversation(conv_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    conversation_service.rename_conversation(conv_id, body.title)
    return {"ok": True}


@router.patch("/{conv_id}", status_code=HTTPStatus.OK)
async def update_conversation_settings(
    conv_id: str,
    body: UpdateSettingsRequest,
    conversation_service: ConversationService = Depends(get_conversation_service),  # noqa: B008
) -> dict[str, Any]:
    conv = conversation_service.get_conversation(conv_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    conversation_service.update_settings(
        conv_id,
        blur_enabled=body.blur_enabled,
        pronunciation_enabled=body.pronunciation_enabled,
    )
    return conversation_service.get_conversation(conv_id)  # type: ignore[no-any-return]
