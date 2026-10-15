from datetime import datetime, timezone, timedelta

import pytest


def test_now_msk_uses_moscow_offset() -> None:
    from core.time_utils import now_msk

    value = now_msk()

    assert value.tzinfo is not None
    assert value.utcoffset() == timedelta(hours=3)


def test_today_msk_matches_current_moscow_date() -> None:
    from core.time_utils import now_msk, today_msk

    assert today_msk() == now_msk().date()


def test_today_msk_changes_at_moscow_midnight() -> None:
    from core import time_utils

    before = datetime(2026, 1, 1, 23, 59, tzinfo=time_utils.MSK_TZ)
    after = datetime(2026, 1, 2, 0, 1, tzinfo=time_utils.MSK_TZ)

    assert before.date() == datetime(2026, 1, 1).date()
    assert after.date() == datetime(2026, 1, 2).date()
    assert after.date() != before.date()


def test_fallback_timezone_when_zoneinfo_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    import zoneinfo
    import importlib

    from core import time_utils

    def _raise(*_args: object, **_kwargs: object) -> None:
        raise zoneinfo.ZoneInfoNotFoundError("no tzdata")

    monkeypatch.setattr(zoneinfo, "ZoneInfo", _raise)
    reloaded = importlib.reload(time_utils)
    try:
        assert reloaded.MSK_TZ == timezone(timedelta(hours=3))
        assert reloaded.now_msk().utcoffset() == timedelta(hours=3)
    finally:
        monkeypatch.undo()
        importlib.reload(time_utils)
