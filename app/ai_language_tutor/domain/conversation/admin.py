from sqladmin import ModelView
from ai_language_tutor.domain.admin_common import TYPE_FORMATTERS, truncate, related_field
from ai_language_tutor.domain.conversation.model import Message, Conversation


class ConversationAdmin(ModelView, model=Conversation):
    column_type_formatters = TYPE_FORMATTERS
    column_list = [
        Conversation.id,
        Conversation.title,
        Conversation.language,
        Conversation.profile,
        Conversation.created_at,
    ]
    column_labels = {
        Conversation.id: "ID",
        Conversation.title: "Заголовок",
        Conversation.language: "Язык",
        Conversation.profile: "Профиль",
        Conversation.created_at: "Создан",
    }
    column_searchable_list = [Conversation.title]
    column_sortable_list = [Conversation.id, Conversation.title, Conversation.created_at]
    column_default_sort = [(Conversation.created_at, True)]


class MessageAdmin(ModelView, model=Message):
    column_type_formatters = TYPE_FORMATTERS
    column_list = [Message.id, Message.conversation, Message.role, Message.content, Message.timestamp]
    column_labels = {
        Message.id: "ID",
        Message.conversation: "Диалог",
        Message.role: "Роль",
        Message.content: "Текст",
        Message.timestamp: "Время",
    }
    column_searchable_list = [Message.content]
    column_sortable_list = [Message.id, Message.role, Message.timestamp]
    column_default_sort = [(Message.timestamp, True)]
    column_formatters = {
        Message.conversation: related_field("title"),
        Message.content: truncate(80),
    }
