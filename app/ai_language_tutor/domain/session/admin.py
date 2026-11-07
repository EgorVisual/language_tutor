from sqladmin import ModelView
from ai_language_tutor.domain.admin_common import TYPE_FORMATTERS, related_field
from ai_language_tutor.domain.session.model import Session


class SessionAdmin(ModelView, model=Session):
    column_type_formatters = TYPE_FORMATTERS
    column_list = [Session.user, Session.created_at, Session.expires_at, Session.user_agent]
    column_labels = {
        Session.user: "Пользователь",
        Session.created_at: "Создана",
        Session.expires_at: "Истекает",
        Session.user_agent: "User-Agent",
    }
    column_searchable_list = [Session.user_agent]
    column_sortable_list = [Session.created_at, Session.expires_at]
    column_default_sort = [(Session.created_at, True)]
    column_formatters = {Session.user: related_field("email")}
    form_include_pk = True
    form_excluded_columns = [Session.user_id]
