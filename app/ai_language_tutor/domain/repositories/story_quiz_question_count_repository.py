from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from ai_language_tutor.domain.story.model import DEFAULT_QUIZ_QUESTION_COUNTS, StoryQuizQuestionCount


class StoryQuizQuestionCountRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_count(self, size: str) -> int:
        row = (
            (await self._session.execute(select(StoryQuizQuestionCount).where(StoryQuizQuestionCount.size == size)))
            .scalars()
            .first()
        )
        if row is not None:
            return row.value  # type: ignore[no-any-return]
        return DEFAULT_QUIZ_QUESTION_COUNTS.get(size, DEFAULT_QUIZ_QUESTION_COUNTS["medium"])  # type: ignore[no-any-return]
