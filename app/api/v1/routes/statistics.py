from http import HTTPStatus
from typing import Literal

from fastapi import Depends, APIRouter, HTTPException
from core.dependecies.auth import get_current_user
from core.dependecies.statistics import get_statistics_service
from ai_language_tutor.domain.user import User
from ai_language_tutor.services.statistics.service import StatisticsService

from api.v1.scheme.statistics import (
    ActivityChartResponse,
    StatisticsSummaryResponse,
)


router = APIRouter(prefix="/statistics")

ActivityPeriod = Literal["7d", "30d", "90d", "365d", "all"]


@router.get("/", status_code=HTTPStatus.OK, response_model=StatisticsSummaryResponse)
async def get_statistics_summary(
    current_user: User = Depends(get_current_user),  # noqa: B008
    statistics_service: StatisticsService = Depends(get_statistics_service),  # noqa: B008
) -> StatisticsSummaryResponse:
    summary = await statistics_service.get_summary(current_user.id)
    if summary is None:
        raise HTTPException(status_code=404, detail="User not found")
    return StatisticsSummaryResponse(**summary)


@router.get("/activity", status_code=HTTPStatus.OK, response_model=ActivityChartResponse)
async def get_activity_chart(
    period: ActivityPeriod = "7d",
    current_user: User = Depends(get_current_user),  # noqa: B008
    statistics_service: StatisticsService = Depends(get_statistics_service),  # noqa: B008
) -> ActivityChartResponse:
    points = await statistics_service.get_activity(current_user.id, period)
    return ActivityChartResponse(points=points)
