from typing import Any

from wtforms import SelectField
from sqladmin import ModelView
from ai_language_tutor.domain.admin_common import TYPE_FORMATTERS
from ai_language_tutor.domain.ai_economy.model import (
    SENTENCE_GRADING_ENABLED_KEY,
    SENTENCE_GRADING_DAILY_LIMIT_KEY,
    SENTENCE_GRADING_SESSION_LIMIT_KEY,
    AiSetting,
)


_AI_SETTING_LABELS: dict[str, str] = {
    SENTENCE_GRADING_ENABLED_KEY: "Оценка предложений включена",
    SENTENCE_GRADING_DAILY_LIMIT_KEY: "Дневной лимит LLM-вызовов",
    SENTENCE_GRADING_SESSION_LIMIT_KEY: "Лимит LLM-вызовов на сессию",
}


def _setting_key_label(model: Any, attribute: Any) -> str:
    value = getattr(model, attribute, None)
    key = str(value) if value is not None else ""
    return _AI_SETTING_LABELS.get(key, key)


class AiSettingAdmin(ModelView, model=AiSetting):
    column_type_formatters = TYPE_FORMATTERS
    column_list = [AiSetting.key, AiSetting.value]
    column_labels = {
        AiSetting.key: "Параметр",
        AiSetting.value: "Значение",
    }
    column_sortable_list = [AiSetting.key, AiSetting.value]
    column_searchable_list = [AiSetting.key]
    column_formatters = {AiSetting.key: _setting_key_label}
    form_columns = [AiSetting.key, AiSetting.value]
    form_include_pk = True
    form_overrides = {"key": SelectField}
    form_args = {
        "key": {"choices": sorted((key, label) for key, label in _AI_SETTING_LABELS.items())},
    }
