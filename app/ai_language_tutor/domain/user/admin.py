from typing import Any

from wtforms import Form, PasswordField
from sqladmin import ModelView
from core.security import hash_password
from starlette.requests import Request
from ai_language_tutor.domain.user.model import User
from ai_language_tutor.domain.admin_common import TYPE_FORMATTERS


class UserAdmin(ModelView, model=User):
    column_type_formatters = TYPE_FORMATTERS
    column_list = [
        User.id,
        User.email,
        User.is_admin,
        User.is_active,
        User.support_language,
        User.total_xp,
        User.current_streak,
        User.freezes_available,
        User.daily_xp_goal,
        User.created_at,
    ]
    column_labels = {
        User.id: "ID",
        User.email: "Email",
        User.is_admin: "Админ",
        User.is_active: "Активен",
        User.support_language: "Язык",
        User.total_xp: "XP",
        User.current_streak: "Серия",
        User.freezes_available: "Заморозки",
        User.daily_xp_goal: "Дневная XP-цель",
        User.created_at: "Создан",
    }
    column_searchable_list = [User.email]
    column_sortable_list = [
        User.id,
        User.email,
        User.is_admin,
        User.is_active,
        User.total_xp,
        User.current_streak,
        User.created_at,
    ]
    column_default_sort = [(User.created_at, True)]
    column_details_exclude_list = [User.password_hash]
    form_excluded_columns = [User.password_hash]

    async def scaffold_form(self, rules: list[str] | None = None) -> type[Form]:
        form_class = await super().scaffold_form(rules)
        form_class.password = PasswordField("Password")
        return form_class

    async def on_model_change(self, data: dict[str, Any], model: Any, is_created: bool, request: Request) -> None:
        password = data.pop("password", None)
        if password:
            model.password_hash = hash_password(password)
