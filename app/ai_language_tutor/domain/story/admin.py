from sqladmin import ModelView
from ai_language_tutor.domain.story.model import Story
from ai_language_tutor.domain.admin_common import TYPE_FORMATTERS, related_field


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
    form_excluded_columns = [Story.sentences, Story.target_words]
