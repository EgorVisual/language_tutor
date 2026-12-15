from fastapi import Depends
from core.database import get_async_db
from core.dependecies.cache import get_cache
from sqlalchemy.ext.asyncio import AsyncSession
from ai_language_tutor.services.exercises.service import ExerciseSessionService
from ai_language_tutor.services.gamification.service import GamificationService
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository
from ai_language_tutor.domain.repositories.ai_economy_repository import AiEconomyRepository
from ai_language_tutor.services.exercises.sentence_grading.openrouter_sentence_grading import (
    OpenRouterSentenceGradingService,
)


async def get_exercise_session_service(db: AsyncSession = Depends(get_async_db)) -> ExerciseSessionService:  # noqa: B008
    return ExerciseSessionService(
        card_repository=CardRepository(db),
        deck_repository=DeckRepository(db),
        gamification_service=GamificationService(db),
        sentence_grading_service=OpenRouterSentenceGradingService(),
        ai_economy_repository=AiEconomyRepository(db),
        cache=get_cache(),
    )
