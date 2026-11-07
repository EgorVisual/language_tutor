from sqladmin import ModelView
from ai_language_tutor.domain.deck.model import Deck
from ai_language_tutor.domain.admin_common import TYPE_FORMATTERS, count_related


class DeckAdmin(ModelView, model=Deck):
    column_type_formatters = TYPE_FORMATTERS
    column_list = [Deck.id, Deck.name, Deck.language, Deck.daily_goal, Deck.cards, Deck.created_at]
    column_labels = {
        Deck.id: "ID",
        Deck.name: "Название",
        Deck.language: "Язык",
        Deck.daily_goal: "Цель/день",
        Deck.cards: "Карточек",
        Deck.created_at: "Создана",
    }
    column_searchable_list = [Deck.name]
    column_sortable_list = [Deck.id, Deck.name, Deck.created_at]
    column_default_sort = [(Deck.id, True)]
    column_formatters = {Deck.cards: count_related()}
