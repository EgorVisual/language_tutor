from datetime import date, tzinfo, datetime, timezone, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


MSK_TZ: tzinfo
try:
    MSK_TZ = ZoneInfo("Europe/Moscow")
except ZoneInfoNotFoundError:
    MSK_TZ = timezone(timedelta(hours=3))


def now_msk() -> datetime:
    return datetime.now(MSK_TZ)


def today_msk() -> date:
    return now_msk().date()
