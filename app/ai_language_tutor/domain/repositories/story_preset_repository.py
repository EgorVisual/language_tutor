from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..story_preset import StoryPreset


class StoryPresetRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def fetch_for_language(self, language: str, user_id: str) -> list[StoryPreset]:
        result = await self._session.execute(
            select(StoryPreset)
            .where(
                StoryPreset.language == language,
                or_(StoryPreset.is_system.is_(True), StoryPreset.user_id == user_id),
            )
            .order_by(StoryPreset.is_system.desc(), StoryPreset.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_by_id(self, preset_id: int) -> StoryPreset | None:
        return (await self._session.execute(select(StoryPreset).where(StoryPreset.id == preset_id))).scalars().first()

    async def get_by_id_for_user(self, preset_id: int, user_id: str) -> StoryPreset | None:
        return (
            (
                await self._session.execute(
                    select(StoryPreset).where(
                        StoryPreset.id == preset_id,
                        or_(StoryPreset.is_system.is_(True), StoryPreset.user_id == user_id),
                    )
                )
            )
            .scalars()
            .first()
        )

    async def create(self, user_id: str, name: str, prompt: str, language: str) -> StoryPreset:
        preset = StoryPreset(
            user_id=user_id,
            name=name,
            prompt=prompt,
            language=language,
            is_system=False,
        )
        self._session.add(preset)
        await self._session.commit()
        await self._session.refresh(preset)
        return preset

    async def update(self, preset_id: int, name: str, prompt: str) -> StoryPreset | None:
        preset = (await self._session.execute(select(StoryPreset).where(StoryPreset.id == preset_id))).scalars().first()
        if preset is None:
            return None
        preset.name = name  # type: ignore[assignment]
        preset.prompt = prompt  # type: ignore[assignment]
        await self._session.commit()
        await self._session.refresh(preset)
        return preset

    async def delete(self, preset_id: int) -> bool:
        preset = (await self._session.execute(select(StoryPreset).where(StoryPreset.id == preset_id))).scalars().first()
        if preset is None:
            return False
        await self._session.delete(preset)
        await self._session.commit()
        return True
