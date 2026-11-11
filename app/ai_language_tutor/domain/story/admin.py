from wtforms import SelectField
from sqladmin import ModelView
from ai_language_tutor.domain.story.model import Story, StoryQuizQuestionCount
from ai_language_tutor.domain.admin_common import TYPE_FORMATTERS, related_field


_QUIZ_QUESTION_COUNT_LABELS = {
    "small": "Small",
    "medium": "Medium",
    "large": "Large",
}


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
