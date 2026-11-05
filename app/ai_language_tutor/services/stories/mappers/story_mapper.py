from typing import Any

from ai_language_tutor.domain.models.story import Story


class StoryMapper:
    @staticmethod
    def to_summary(story: Story) -> dict[str, Any]:
        return {
            "id": story.id,
            "deck_id": story.deck_id,
            "title": story.title,
            "size": story.size,
            "level": story.level,
            "language": story.language,
            "translation_language": story.translation_language,
            "genre": story.genre,
            "genre_custom": story.genre_custom,
            "preset_id": story.preset_id,
            "created_at": story.created_at.isoformat(),
        }

    @staticmethod
    def to_dict(story: Story) -> dict[str, Any]:
        return {
            "id": story.id,
            "deck_id": story.deck_id,
            "title": story.title,
            "size": story.size,
            "level": story.level,
            "language": story.language,
            "translation_language": story.translation_language,
            "genre": story.genre,
            "genre_custom": story.genre_custom,
            "preset_id": story.preset_id,
            "sentences": story.sentences or [],
            "target_words": story.target_words or [],
            "created_at": story.created_at.isoformat(),
        }


story_summary_to_dict = StoryMapper.to_summary
story_to_dict = StoryMapper.to_dict
