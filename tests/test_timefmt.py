"""Relative time formatting."""

from datetime import datetime, timedelta, timezone

from accounthub.utils.timefmt import relative_time


def test_never():
    assert relative_time(None) == "Never"


def test_just_now():
    now = datetime(2026, 8, 26, 12, 0, tzinfo=timezone.utc)
    assert relative_time("2026-08-26T11:59:40+00:00", now) == "Just now"


def test_minutes():
    now = datetime(2026, 8, 26, 12, 0, tzinfo=timezone.utc)
    assert relative_time("2026-08-26T11:55:00+00:00", now) == "5 min ago"


def test_hours():
    now = datetime(2026, 8, 26, 12, 0, tzinfo=timezone.utc)
    assert relative_time("2026-08-26T09:00:00+00:00", now) == "3 h ago"


def test_yesterday_uses_calendar_day():
    now_local = datetime.now().astimezone()
    now = datetime(now_local.year, now_local.month, now_local.day, 15, 0,
                   tzinfo=now_local.tzinfo)
    value = (now - timedelta(hours=24)).isoformat()
    assert relative_time(value, now) == "Yesterday"


def test_days():
    now = datetime(2026, 8, 26, 12, 0, tzinfo=timezone.utc)
    assert relative_time("2026-08-22T12:00:00+00:00", now) == "4 d ago"


def test_old_date_shows_calendar_date():
    now = datetime(2026, 8, 26, tzinfo=timezone.utc)
    value = datetime(2025, 1, 5, tzinfo=timezone.utc).isoformat()
    local = datetime(2025, 1, 5, tzinfo=timezone.utc).astimezone()
    expected = f"{local:%b} {local.day}, {local.year}"
    assert relative_time(value, now) == expected


def test_invalid_value():
    assert relative_time("garbage") == "Never"
