from fastapi import Depends
from core.database import get_async_db
from sqlalchemy.ext.asyncio import AsyncSession
from core.dependecies.translation import get_word_translator
from ai_language_tutor.services.decks.service import DeckService
from ai_language_tutor.services.decks.processing.service import DeckProcessingService
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository
from ai_language_tutor.services.decks.difficulty_scoring.openrouter_scorer import OpenRouterDifficultyScorer


async def get_deck_service(db: AsyncSession = Depends(get_async_db)) -> DeckService:  # noqa: B008
    return DeckService(DeckRepository(db))


async def get_deck_processing_service(db: AsyncSession = Depends(get_async_db)) -> DeckProcessingService:  # noqa: B008
    return DeckProcessingService(
        card_repository=CardRepository(db),
        deck_repository=DeckRepository(db),
        scorer=OpenRouterDifficultyScorer(),
        translator=get_word_translator(),
    )
