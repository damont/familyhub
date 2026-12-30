from datetime import date, datetime, timedelta, timezone

DAY_NAMES = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def day_name(value):
    """"Wednesday, December 30" -> "wednesday". Anything not starting with a day is left as it is."""
    if isinstance(value, str):
        words = value.replace(",", " ").split()
        if words and words[0].lower() in DAY_NAMES:
            return words[0].lower()
    return value


def naive_utc(value: datetime) -> datetime:
    return value.astimezone(timezone.utc).replace(tzinfo=None) if value.tzinfo else value


def get_week_start(value: datetime) -> datetime:
    """Midnight on the Monday of the week containing the given date."""
    value = naive_utc(value)
    monday = value - timedelta(days=value.weekday())
    return monday.replace(hour=0, minute=0, second=0, microsecond=0)


def get_week_end(value: datetime) -> datetime:
    return (get_week_start(value) + timedelta(days=6)).replace(hour=23, minute=59, second=59, microsecond=999000)


def monday_of(value: date) -> date:
    return value - timedelta(days=value.weekday())


def mondays(start: date, end: date) -> list[date]:
    current, last, out = monday_of(start), monday_of(end), []
    while current <= last:
        out.append(current)
        current += timedelta(days=7)
    return out
