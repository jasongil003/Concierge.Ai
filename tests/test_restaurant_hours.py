from datetime import datetime, timezone

import pytest

from app.restaurant_hours import restaurant_open_now


@pytest.mark.parametrize(
    ("instant", "expected"),
    [
        ("2026-11-30T03:29:00+00:00", False),
        ("2026-11-30T03:30:00+00:00", True),
        ("2026-11-30T06:30:00+00:00", False),
        ("2026-11-30T09:30:00+00:00", True),
        ("2026-11-30T14:00:00+00:00", False),
    ],
)
def test_split_periods_use_property_local_time_and_half_open_ranges(instant, expected):
    restaurant = {"status": "open", "opening_hours": {"monday": "11:30–14:30; 17:30-22:00"}}
    assert restaurant_open_now(restaurant, "Asia/Manila", now=datetime.fromisoformat(instant)) is expected


def test_overnight_window_continues_into_next_day():
    restaurant = {"status": "open", "opening_hours": {"sunday": "22:00-02:00", "monday": "Closed"}}
    before_close = datetime.fromisoformat("2026-11-29T17:59:00+00:00")
    after_close = datetime.fromisoformat("2026-11-29T18:00:00+00:00")
    assert restaurant_open_now(restaurant, "Asia/Manila", now=before_close) is True
    assert restaurant_open_now(restaurant, "Asia/Manila", now=after_close) is False


@pytest.mark.parametrize("hours", [{"display": "Evening"}, {"monday": "11:60-12:00"}, {"monday": "10:00-24:30"}])
def test_missing_or_invalid_structured_schedule_is_unknown(hours):
    now = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)
    assert restaurant_open_now({"status": "open", "opening_hours": hours}, "Asia/Manila", now=now) is None


def test_manual_unavailability_overrides_schedule():
    now = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)
    restaurant = {"status": "open", "live_status": "private event", "opening_hours": {"monday": "24 hours"}}
    assert restaurant_open_now(restaurant, "Asia/Manila", now=now) is False
