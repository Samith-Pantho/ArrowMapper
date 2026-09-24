import threading
from datetime import datetime, timedelta, timezone

_monotonic_lock = threading.Lock()
_last_issued: datetime | None = None
# How far the monotonic bump below is allowed to run ahead of the real system
# clock. Without a cap, thousands of same-microsecond collisions during a busy
# process (e.g. a large test run hammering create_dt columns) can compound into
# whole seconds of drift — enough that a JWT `exp` computed from this clock as
# "N seconds ago" was still, per the real system clock jose validates against,
# in the future. 50ms is far more than any same-request row burst needs for
# ordering, so it never affects that guarantee.
_MAX_DRIFT = timedelta(milliseconds=50)


def utcnow() -> datetime:
    """Naive UTC datetime, replacing the deprecated datetime.utcnow().

    Strictly increasing within the process (up to _MAX_DRIFT ahead of the real
    clock). The system clock advances only once every ~15ms on Windows, so every
    row written during a single request would otherwise share one timestamp and
    any ordering over that column would be arbitrary — which is how a document's
    rows lost their insertion order and how two versions saved in quick
    succession could both look like the latest.
    """
    global _last_issued
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    with _monotonic_lock:
        if _last_issued is not None and now <= _last_issued:
            bumped = _last_issued + timedelta(microseconds=1)
            if bumped - now <= _MAX_DRIFT:
                now = bumped
        _last_issued = now
    return now


def utcfromtimestamp(timestamp: float) -> datetime:
    """Naive UTC datetime from a Unix timestamp, replacing the deprecated datetime.utcfromtimestamp()."""
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).replace(tzinfo=None)
