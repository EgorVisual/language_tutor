from sqladmin import ModelView
from ai_language_tutor.domain.admin_common import TYPE_FORMATTERS
from ai_language_tutor.domain.story_preset.model import StoryPreset


class StoryPresetAdmin(ModelView, model=StoryPreset):
    column_type_formatters = TYPE_FORMATTERS
    column_list = [
        StoryPreset.id,
        StoryPreset.name,
        StoryPreset.language,
        StoryPreset.is_system,
        StoryPreset.created_at,
    ]
    column_labels = {
        StoryPreset.id: "ID",
        StoryPreset.name: "Название",
        StoryPreset.language: "Язык",
        StoryPreset.is_system: "Системный",
        StoryPreset.created_at: "Создан",
    }
    column_searchable_list = [StoryPreset.name]
    column_sortable_list = [StoryPreset.id, StoryPreset.name, StoryPreset.created_at]
    column_default_sort = [(StoryPreset.id, True)]
