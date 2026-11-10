from http import HTTPStatus
from datetime import date

from fastapi import Depends, APIRouter
from core.dependecies.auth import get_current_user
from core.dependecies.activity import get_activity_log_service
from ai_language_tutor.domain.user import User
from ai_language_tutor.services.activity.service import ActivityLogService

from api.v1.scheme.activity import ActivityEventResponse


router = APIRouter(prefix="/activity")


@router.get("/", status_code=HTTPStatus.OK, response_model=list[ActivityEventResponse])
async def list_activity(
    event_type: str | None = None,
    msk_date_from: date | None = None,
    msk_date_to: date | None = None,
    limit: int = 20,
    offset: int = 0,
    current_user: User = Depends(get_current_user),  # noqa: B008
    activity_log_service: ActivityLogService = Depends(get_activity_log_service),  # noqa: B008
) -> list[ActivityEventResponse]:
    events = await activity_log_service.list_events(
        current_user.id,
        event_type=event_type,
        msk_date_from=msk_date_from,
        msk_date_to=msk_date_to,
        limit=limit,
        offset=offset,
    )
    return [ActivityEventResponse(**event) for event in events]
