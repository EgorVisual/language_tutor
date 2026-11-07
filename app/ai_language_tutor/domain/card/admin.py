from sqladmin import ModelView
from ai_language_tutor.domain.card.model import Card
from ai_language_tutor.domain.admin_common import TYPE_FORMATTERS, truncate, related_field


class CardAdmin(ModelView, model=Card):
    column_type_formatters = TYPE_FORMATTERS
    column_list = [Card.id, Card.front, Card.back, Card.deck, Card.difficulty, Card.created_at]
    column_labels = {
        Card.id: "ID",
        Card.front: "Лицевая",
        Card.back: "Обратная",
        Card.deck: "Колода",
        Card.difficulty: "Сложность",
        Card.created_at: "Создана",
    }
    column_searchable_list = [Card.front, Card.back]
    column_sortable_list = [Card.id, Card.front, Card.difficulty, Card.created_at]
    column_default_sort = [(Card.id, True)]
    column_formatters = {
        Card.deck: related_field("name"),
        Card.back: truncate(80),
    }
    form_excluded_columns = [Card.translations]
