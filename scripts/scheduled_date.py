"""Resolve the intended Beijing-date slot for delayed daily cron runs.

GitHub's schedule event exposes the cron expression, not its original timestamp.
Use the most recent configured slot; never relabel quotes to fit that slot.
Manual/local invocations retain the current Beijing date.
"""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Shanghai")

def target_date(now, event_name, hour, minute, weekdays=False):
    local = now.astimezone(TZ)
    day = local.date()
    if event_name == "schedule":
        if (local.hour, local.minute) < (hour, minute):
            day -= timedelta(days=1)
        if weekdays:
            while day.weekday() >= 5:
                day -= timedelta(days=1)
    return day.isoformat()
