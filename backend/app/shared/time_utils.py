import threading
from datetime import datetime, timedelta, timezone

_monotonic_lock = threading.Lock()
_last_issued: datetime | None = None


def utcnow() -> datetime:
    """Naive UTC datetime, replacing the deprecated datetime.utcnow().

    Strictly increasing within the process. The system clock advances only once
    every ~15ms on Windows, so every row written during a single request would
    otherwise share one timestamp and any ordering over that column would be
    arbitrary — which is how a document's rows lost their insertion order and
    how two versions saved in quick succession could both look like the latest.
    """
    global _last_issued
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    with _monotonic_lock:
        if _last_issued is not None and now <= _last_issued:
            now = _last_issued + timedelta(microseconds=1)
        _last_issued = now
    return now


def utcfromtimestamp(timestamp: float) -> datetime:
    """Naive UTC datetime from a Unix timestamp, replacing the deprecated datetime.utcfromtimestamp()."""
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).replace(tzinfo=None)
