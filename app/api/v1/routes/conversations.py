from http import HTTPStatus
from typing import Any

from fastapi import Depends, APIRouter, HTTPException
from pydantic import BaseModel
from core.dependecies.auth import get_current_user
from core.dependecies.conversations import get_conversation_service
from ai_language_tutor.domain.models.user import User
from ai_language_tutor.services.conversations.service import ConversationService
from ai_language_tutor.prompts.language_tutor.profiles import PROFILES, DEFAULT_PROFILE


router = APIRouter(prefix="/conversations")


class CreateConversationRequest(BaseModel):
    profile: str = DEFAULT_PROFILE
    blur_enabled: bool = False
    pronunciation_enabled: bool = True


class UpdateSettingsRequest(BaseModel):
    blur_enabled: bool | None = None
    pronunciation_enabled: bool | None = None


class RenameRequest(BaseModel):
    title: str


@router.get("/profiles", status_code=HTTPStatus.OK)
async def list_profiles(
    current_user: User = Depends(get_current_user),  # noqa: B008
) -> list[dict[str, str]]:
    return [
        {"key": key, "title": meta["title"], "description": meta["description"]}
        for key, meta in PROFILES.items()
    ]


@router.get("/", status_code=HTTPStatus.OK)
async def list_conversations(
    current_user: User = Depends(get_current_user),  # noqa: B008
    conversation_service: ConversationService = Depends(get_conversation_service),  # noqa: B008
) -> list[dict[str, Any]]:
    return conversation_service.list_conversations(current_user.id)  # type: ignore[no-any-return]


@router.post("/", status_code=HTTPStatus.CREATED)
async def create_conversation(
    body: CreateConversationRequest | None = None,
    current_user: User = Depends(get_current_user),  # noqa: B008
    conversation_service: ConversationService = Depends(get_conversation_service),  # noqa: B008
) -> dict[str, Any]:
    if body is not None and body.profile not in PROFILES:
        raise HTTPException(status_code=400, detail="Unknown profile")
    request = body or CreateConversationRequest()
    return conversation_service.create_conversation(  # type: ignore[no-any-return]
        user_id=current_user.id,
        profile=request.profile,
        blur_enabled=request.blur_enabled,
        pronunciation_enabled=request.pronunciation_enabled,
    )


@router.get("/{conv_id}", status_code=HTTPStatus.OK)
async def get_conversation(
    conv_id: str,
    current_user: User = Depends(get_current_user),  # noqa: B008
    conversation_service: ConversationService = Depends(get_conversation_service),  # noqa: B008
) -> dict[str, Any]:
    conv = conversation_service.get_conversation(conv_id, current_user.id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    messages = conversation_service.get_messages(conv_id, current_user.id)
    conv["messages"] = messages
    return conv  # type: ignore[no-any-return]


@router.delete("/{conv_id}", status_code=HTTPStatus.OK)
async def delete_conversation(
    conv_id: str,
    current_user: User = Depends(get_current_user),  # noqa: B008
    conversation_service: ConversationService = Depends(get_conversation_service),  # noqa: B008
) -> dict[str, bool]:
    if not conversation_service.delete_conversation(conv_id, current_user.id):
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"ok": True}


@router.put("/{conv_id}", status_code=HTTPStatus.OK)
async def rename_conversation(
    conv_id: str,
    body: RenameRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    conversation_service: ConversationService = Depends(get_conversation_service),  # noqa: B008
) -> dict[str, bool]:
    if not conversation_service.rename_conversation(conv_id, current_user.id, body.title):
        raise HTTPException(status_code=404, detail="Conversation not found")
    return {"ok": True}


@router.patch("/{conv_id}", status_code=HTTPStatus.OK)
async def update_conversation_settings(
    conv_id: str,
    body: UpdateSettingsRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    conversation_service: ConversationService = Depends(get_conversation_service),  # noqa: B008
) -> dict[str, Any]:
    conv = conversation_service.get_conversation(conv_id, current_user.id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    conversation_service.update_settings(
        conv_id,
        current_user.id,
        blur_enabled=body.blur_enabled,
        pronunciation_enabled=body.pronunciation_enabled,
    )
    return conversation_service.get_conversation(conv_id, current_user.id)  # type: ignore[no-any-return]
