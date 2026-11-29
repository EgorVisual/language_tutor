from wtforms import SelectField
from sqladmin import ModelView
from ai_language_tutor.domain.admin_common import TYPE_FORMATTERS
from ai_language_tutor.domain.gamification.model import XpCoefficient, XpCoefficientKey


_XP_COEFFICIENT_LABELS = {
    XpCoefficientKey.CARD_REVIEW: "Повторение карточки",
    XpCoefficientKey.CHAT_MESSAGE: "Реплика в чате",
    XpCoefficientKey.CHAT_DAILY_CAP: "Дневной потолок чата",
    XpCoefficientKey.STORY_SMALL: "История (small)",
    XpCoefficientKey.STORY_MEDIUM: "История (medium)",
    XpCoefficientKey.STORY_LARGE: "История (large)",
    XpCoefficientKey.EXERCISE_SESSION: "Сессия упражнений",
}


class XpCoefficientAdmin(ModelView, model=XpCoefficient):
    column_type_formatters = TYPE_FORMATTERS
    column_list = [XpCoefficient.key, XpCoefficient.value]
    column_labels = {
        XpCoefficient.key: "Ключ",
        XpCoefficient.value: "Значение",
    }
    column_sortable_list = [XpCoefficient.key, XpCoefficient.value]
    column_searchable_list = [XpCoefficient.key]
    form_columns = [XpCoefficient.key, XpCoefficient.value]
    form_include_pk = True
    form_overrides = {
        "key": SelectField,
    }
    form_args = {
        "key": {
            "choices": [(key.value, _XP_COEFFICIENT_LABELS[key]) for key in XpCoefficientKey],
        },
        "value": {
            "default": 1,
        },
    }
