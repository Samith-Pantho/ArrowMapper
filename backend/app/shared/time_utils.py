from datetime import datetime, timezone


def utcnow() -> datetime:
    """Naive UTC datetime, replacing the deprecated datetime.utcnow()."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def utcfromtimestamp(timestamp: float) -> datetime:
    """Naive UTC datetime from a Unix timestamp, replacing the deprecated datetime.utcfromtimestamp()."""
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).replace(tzinfo=None)
