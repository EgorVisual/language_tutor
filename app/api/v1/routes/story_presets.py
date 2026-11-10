from http import HTTPStatus
from typing import Any

from fastapi import Depends, APIRouter, HTTPException
from core.dependecies.auth import get_current_user
from ai_language_tutor.domain.user import User
from core.dependecies.story_presets import get_story_preset_service
from ai_language_tutor.services.stories.presets.service import (
    StoryPresetService,
    StoryPresetLanguageError,
    StoryPresetNotFoundError,
    StoryPresetValidationError,
    SystemPresetModificationError,
)

from api.v1.scheme.story_presets import (
    StoryPresetResponse,
    StoryPresetCreateRequest,
    StoryPresetUpdateRequest,
)


router = APIRouter(prefix="/story-presets")


@router.get("/", status_code=HTTPStatus.OK, response_model=list[StoryPresetResponse])
async def list_presets(
    language: str,
    current_user: User = Depends(get_current_user),  # noqa: B008
    preset_service: StoryPresetService = Depends(get_story_preset_service),  # noqa: B008
) -> list[dict[str, Any]]:
    return await preset_service.list_presets(language, current_user.id)  # type: ignore[no-any-return]


@router.post("/", status_code=HTTPStatus.CREATED, response_model=StoryPresetResponse)
async def create_preset(
    body: StoryPresetCreateRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    preset_service: StoryPresetService = Depends(get_story_preset_service),  # noqa: B008
) -> dict[str, Any]:
    try:
        return await preset_service.create_preset(current_user.id, body.name, body.prompt, body.language)  # type: ignore[no-any-return]
    except StoryPresetValidationError:
        raise HTTPException(status_code=422, detail="Name and prompt must not be empty")
    except StoryPresetLanguageError:
        raise HTTPException(status_code=422, detail="Unknown language code")


@router.patch("/{preset_id}", status_code=HTTPStatus.OK, response_model=StoryPresetResponse)
async def update_preset(
    preset_id: int,
    body: StoryPresetUpdateRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    preset_service: StoryPresetService = Depends(get_story_preset_service),  # noqa: B008
) -> dict[str, Any]:
    try:
        return await preset_service.update_preset(preset_id, current_user.id, body.name, body.prompt)  # type: ignore[no-any-return]
    except StoryPresetNotFoundError:
        raise HTTPException(status_code=404, detail="Preset not found")
    except SystemPresetModificationError:
        raise HTTPException(status_code=403, detail="System presets cannot be modified")
    except StoryPresetValidationError:
        raise HTTPException(status_code=422, detail="Name and prompt must not be empty")


@router.delete("/{preset_id}", status_code=HTTPStatus.OK)
async def delete_preset(
    preset_id: int,
    current_user: User = Depends(get_current_user),  # noqa: B008
    preset_service: StoryPresetService = Depends(get_story_preset_service),  # noqa: B008
) -> dict[str, bool]:
    try:
        if not await preset_service.delete_preset(preset_id, current_user.id):
            raise HTTPException(status_code=404, detail="Preset not found")
    except StoryPresetNotFoundError:
        raise HTTPException(status_code=404, detail="Preset not found")
    except SystemPresetModificationError:
        raise HTTPException(status_code=403, detail="System presets cannot be modified")
    return {"ok": True}
