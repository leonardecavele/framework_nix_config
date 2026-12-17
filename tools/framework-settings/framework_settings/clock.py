"""The taskbar uses a fixed numeric format, independent of LC_TIME."""

from datetime import datetime


def face(local: datetime) -> str:
    hour = local.hour % 12 or 12
    suffix = "AM" if local.hour < 12 else "PM"
    return f"{hour}:{local.minute:02d} {suffix}\n{local.day:02d}/{local.month:02d}/{local.year:04d}"


def until_minute(local: datetime) -> int:
    return (60 - local.second) * 1000 - local.microsecond // 1000
