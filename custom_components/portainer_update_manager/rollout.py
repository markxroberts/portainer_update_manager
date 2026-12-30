"""Persistent removal and maintenance-window decisions, independent of HA."""

from datetime import datetime, time, timedelta


def still_retired(*, native_available: bool, authoritative: bool, present: bool) -> bool:
    """An offline bridge is not evidence that a retired container returned."""
    return not native_available and not (authoritative and present)


def window_date(now: datetime, start: time, end: time) -> str:
    """Local date of window opening, including the part after midnight."""
    day = now.date()
    if start > end and now.time() < end:
        day -= timedelta(days=1)
    return day.isoformat()


def group_names(value: str) -> list[str]:
    """Keep exact Docker names in the user's preferred order."""
    return list(dict.fromkeys(x.strip() for x in value.split(",") if x.strip()))


def group_block(names, containers, authoritative, checks, window, last_window):
    """Require a live, single-engine inventory and positive readiness evidence."""
    if last_window and last_window >= window:
        return "group_window_used"
    if not authoritative:
        return "group_inventory_unavailable"
    for name in names:
        item = containers.get(name)
        if not item or item.state != "running" or item.health not in (None, "", "healthy"):
            return "group_container_not_ready"
    if not all(checks):
        return "group_sensor_not_ready"
    return None
