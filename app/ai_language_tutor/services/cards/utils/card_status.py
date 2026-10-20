from enum import StrEnum
from datetime import datetime, timezone

from sqlalchemy import or_, and_
from sqlalchemy.sql.elements import ColumnElement
from ai_language_tutor.domain.models.card import Card


class CardStatus(StrEnum):
    NEW = "new"
    LEARNING = "learning"
    WAITING = "waiting"


def card_status(card: Card, now: datetime) -> CardStatus:
    seen = card.repetitions > 0 or card.interval_minutes > 0
    if not seen:
        return CardStatus.NEW
    due_at = card.due_at
    if due_at.tzinfo is None:
        due_at = due_at.replace(tzinfo=timezone.utc)
    if due_at <= now:
        return CardStatus.LEARNING
    return CardStatus.WAITING


def sql_is_new() -> ColumnElement[bool]:
    return and_(Card.repetitions == 0, Card.interval_minutes == 0)


def sql_is_seen() -> ColumnElement[bool]:
    return or_(Card.repetitions > 0, Card.interval_minutes > 0)


def sql_is_learning(now: datetime) -> ColumnElement[bool]:
    return and_(sql_is_seen(), Card.due_at <= now)


def sql_is_waiting(now: datetime) -> ColumnElement[bool]:
    return and_(sql_is_seen(), Card.due_at > now)
