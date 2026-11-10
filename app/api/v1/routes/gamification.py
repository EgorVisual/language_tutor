from http import HTTPStatus

from fastapi import Depends, APIRouter, HTTPException
from core.dependecies.auth import get_current_user
from ai_language_tutor.domain.user import User
from core.dependecies.gamification import get_gamification_service
from ai_language_tutor.services.gamification.service import GamificationService

from api.v1.scheme.gamification import GamificationSummary, DailyGoalUpdateRequest


router = APIRouter(prefix="/gamification")


@router.get("/", status_code=HTTPStatus.OK, response_model=GamificationSummary)
async def get_gamification_summary(
    current_user: User = Depends(get_current_user),  # noqa: B008
    gamification_service: GamificationService = Depends(get_gamification_service),  # noqa: B008
) -> GamificationSummary:
    summary = await gamification_service.get_summary(current_user.id)
    if summary is None:
        raise HTTPException(status_code=404, detail="User not found")
    return GamificationSummary(**summary)


@router.put("/daily-goal", status_code=HTTPStatus.OK, response_model=GamificationSummary)
async def set_daily_goal(
    body: DailyGoalUpdateRequest,
    current_user: User = Depends(get_current_user),  # noqa: B008
    gamification_service: GamificationService = Depends(get_gamification_service),  # noqa: B008
) -> GamificationSummary:
    summary = await gamification_service.set_daily_goal(current_user.id, body.daily_goal)
    if summary is None:
        raise HTTPException(status_code=404, detail="User not found")
    return GamificationSummary(**summary)
