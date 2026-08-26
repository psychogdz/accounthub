"""Human-friendly relative timestamps ("2 min ago", "Yesterday", ...)."""

from __future__ import annotations

from datetime import datetime, timezone


def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def relative_time(value: str | None, now: datetime | None = None) -> str:
    parsed = parse_iso(value)
    if parsed is None:
        return "Never"
    now = now or datetime.now(timezone.utc)
    seconds = max(0.0, (now - parsed).total_seconds())
    if seconds < 60:
        return "Just now"
    minutes = int(seconds // 60)
    if minutes < 60:
        return f"{minutes} min ago"
    hours = int(seconds // 3600)
    if hours < 24:
        return f"{hours} h ago"
    local = parsed.astimezone()
    days_calendar = (now.astimezone().date() - local.date()).days
    if days_calendar == 1:
        return "Yesterday"
    days = int(seconds // 86400)
    if days < 7:
        return f"{days} d ago"
    return f"{local:%b} {local.day}, {local.year}"
