from typing import Any

from wtforms import SelectField
from sqladmin import ModelView
from ai_language_tutor.domain.story.model import (
    STORY_SIZES,
    TEMPERATURE_KEY,
    SIZE_SPEC_FIELDS,
    VALIDATION_ATTEMPTS_KEY,
    Story,
    StoryQuizQuestionCount,
    StoryGenerationSettings,
    size_spec_key,
    word_quota_key,
)
from ai_language_tutor.domain.admin_common import TYPE_FORMATTERS, related_field


_QUIZ_QUESTION_COUNT_LABELS = {
    "small": "Small",
    "medium": "Medium",
    "large": "Large",
}

_SIZE_SPEC_FIELD_LABELS = {
    "min_words": "Мин. слов",
    "max_words": "Макс. слов",
    "sentences_min": "Мин. предложений",
    "sentences_max": "Макс. предложений",
}

_STORY_GENERATION_SETTING_LABELS: dict[str, str] = {
    VALIDATION_ATTEMPTS_KEY: "Попытки валидации",
    TEMPERATURE_KEY: "Temperature",
}
for _size in STORY_SIZES:
    _STORY_GENERATION_SETTING_LABELS[word_quota_key(_size)] = f"Квота слов ({_size})"
    for _field in SIZE_SPEC_FIELDS:
        _STORY_GENERATION_SETTING_LABELS[size_spec_key(_size, _field)] = f"{_SIZE_SPEC_FIELD_LABELS[_field]} ({_size})"


class StoryAdmin(ModelView, model=Story):
    column_type_formatters = TYPE_FORMATTERS
    column_list = [Story.id, Story.title, Story.language, Story.size, Story.level, Story.deck, Story.created_at]
    column_labels = {
        Story.id: "ID",
        Story.title: "Заголовок",
        Story.language: "Язык",
        Story.size: "Размер",
        Story.level: "Уровень",
        Story.deck: "Колода",
        Story.created_at: "Создана",
    }
    column_searchable_list = [Story.title]
    column_sortable_list = [Story.id, Story.title, Story.level, Story.created_at]
    column_default_sort = [(Story.created_at, True)]
    column_formatters = {Story.deck: related_field("name")}
    form_excluded_columns = [Story.sentences, Story.target_words, Story.questions, Story.status]


class StoryQuizQuestionCountAdmin(ModelView, model=StoryQuizQuestionCount):
    column_type_formatters = TYPE_FORMATTERS
    column_list = [StoryQuizQuestionCount.size, StoryQuizQuestionCount.value]
    column_labels = {
        StoryQuizQuestionCount.size: "Размер",
        StoryQuizQuestionCount.value: "Количество вопросов",
    }
    column_sortable_list = [StoryQuizQuestionCount.size, StoryQuizQuestionCount.value]
    column_searchable_list = [StoryQuizQuestionCount.size]
    form_columns = [StoryQuizQuestionCount.size, StoryQuizQuestionCount.value]
    form_include_pk = True
    form_overrides = {
        "size": SelectField,
    }
    form_args = {
        "size": {
            "choices": [(size, _QUIZ_QUESTION_COUNT_LABELS[size]) for size in ("small", "medium", "large")],
        },
        "value": {
            "default": 5,
        },
    }


def _setting_key_label(model: Any, attribute: Any) -> str:
    value = getattr(model, attribute, None)
    key = str(value) if value is not None else ""
    return _STORY_GENERATION_SETTING_LABELS.get(key, key)


class StoryGenerationSettingsAdmin(ModelView, model=StoryGenerationSettings):
    column_type_formatters = TYPE_FORMATTERS
    column_list = [StoryGenerationSettings.key, StoryGenerationSettings.value]
    column_labels = {
        StoryGenerationSettings.key: "Параметр",
        StoryGenerationSettings.value: "Значение",
    }
    column_sortable_list = [StoryGenerationSettings.key, StoryGenerationSettings.value]
    column_searchable_list = [StoryGenerationSettings.key]
    column_formatters = {StoryGenerationSettings.key: _setting_key_label}
    form_columns = [StoryGenerationSettings.key, StoryGenerationSettings.value]
    form_include_pk = True
    form_overrides = {
        "key": SelectField,
    }
    form_args = {
        "key": {
            "choices": sorted((key, label) for key, label in _STORY_GENERATION_SETTING_LABELS.items()),
        },
    }
