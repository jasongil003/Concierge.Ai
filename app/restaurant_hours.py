"""Evaluate guest dining availability from the property's weekly schedule."""

import re
from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

_DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
_UNAVAILABLE = frozenset({
    "closed", "temporarily_closed", "full", "maintenance", "private_event", "disabled", "archived",
})
_CLOCK = r"(?:[01]?[0-9]|2[0-4]):[0-5][0-9]"
_WINDOW = re.compile(rf"({_CLOCK})\s*[-–—]\s*({_CLOCK})")


def _minutes(value: str) -> int:
    hours, minutes = map(int, value.split(":"))
    return hours * 60 + minutes


def _day_windows(value: Any) -> list[tuple[int, int]] | None:
    if not isinstance(value, str):
        return None
    value = value.strip().casefold()
    if value == "closed":
        return []
    if value in {"24 hours", "24h", "24/7"}:
        return [(0, 1440)]
    windows = []
    for period in re.split(r"\s*[,;/]\s*", value):
        match = _WINDOW.fullmatch(period)
        if not match:
            return None
        start, end = map(_minutes, match.groups())
        if start >= 1440 or end > 1440 or start == end:
            return None
        windows.append((start, end))
    return windows


def restaurant_open_now(
    restaurant: dict[str, Any], timezone_name: str, *, now: datetime | None = None
) -> bool | None:
    status = str(restaurant.get("live_status") or restaurant.get("status") or "").casefold().replace(" ", "_")
    if status in _UNAVAILABLE:
        return False
    schedule = restaurant.get("opening_hours")
    if status != "open" or not isinstance(schedule, dict):
        return None
    try:
        zone = ZoneInfo(timezone_name)
    except (TypeError, ValueError, ZoneInfoNotFoundError):
        return None
    instant = datetime.now(timezone.utc) if now is None else now
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise ValueError("Availability requires a timezone-aware instant.")
    local = instant.astimezone(zone)
    minute = local.hour * 60 + local.minute
    today = _day_windows(schedule.get(_DAYS[local.weekday()]))
    previous_day = _DAYS[(local.weekday() - 1) % 7]
    previous = _day_windows(schedule.get(previous_day))
    if previous is not None and any(end < start and minute < end for start, end in previous):
        return True
    if today is None:
        return None
    if any(start <= minute and (end < start or minute < end) for start, end in today):
        return True
    if previous_day in schedule and previous is None:
        return None
    return False
