from collections.abc import Callable

from sqlalchemy import inspect, create_engine
from sqlalchemy.pool import StaticPool
from alembic.migration import MigrationContext
from sqlalchemy.engine import Engine
from alembic.operations import Operations
from migrations.versions.fa2e5cd718c2_add_activity_events import upgrade, downgrade


def _apply(db_engine: Engine, fn: Callable[[], None]) -> None:
    with db_engine.begin() as connection:
        context = MigrationContext.configure(connection)
        with Operations.context(context):
            fn()


def _engine() -> Engine:
    return create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)


def test_upgrade_creates_table_and_indexes() -> None:
    db_engine = _engine()

    _apply(db_engine, upgrade)

    inspector = inspect(db_engine)
    assert "activity_events" in inspector.get_table_names()
    index_names = {index["name"] for index in inspector.get_indexes("activity_events")}
    assert "ix_activity_events_user_id" in index_names
    assert "ix_activity_events_event_type" in index_names
    assert "ix_activity_events_msk_date" in index_names
    assert "ix_activity_events_user_event_msk" in index_names
    db_engine.dispose()


def test_downgrade_drops_table() -> None:
    db_engine = _engine()
    _apply(db_engine, upgrade)

    _apply(db_engine, downgrade)

    assert "activity_events" not in inspect(db_engine).get_table_names()
    db_engine.dispose()
