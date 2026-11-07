from typing import Any
from datetime import date, datetime
from collections.abc import Callable

from sqladmin import ModelView


def format_datetime(value: datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S")


def format_date(value: date) -> str:
    return value.strftime("%Y-%m-%d")


def related_field(field: str) -> Callable[[Any, Any], str]:
    def formatter(model: Any, attribute: Any) -> str:
        related = getattr(model, attribute, None)
        return str(getattr(related, field)) if related else ""

    return formatter


def truncate(length: int) -> Callable[[Any, Any], str]:
    def formatter(model: Any, attribute: Any) -> str:
        value = getattr(model, attribute, None)
        text = str(value) if value is not None else ""
        return text if len(text) <= length else text[:length] + "…"

    return formatter


def count_related() -> Callable[[Any, Any], str]:
    def formatter(model: Any, attribute: Any) -> str:
        value = getattr(model, attribute, None)
        return str(len(value)) if value else "0"

    return formatter


TYPE_FORMATTERS: dict = {
    **ModelView.column_type_formatters,
    datetime: format_datetime,
    date: format_date,
}
