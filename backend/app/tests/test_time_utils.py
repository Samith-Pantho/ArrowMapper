from datetime import datetime, timedelta, timezone

import app.shared.time_utils as time_utils
from app.shared.time_utils import utcfromtimestamp, utcnow


class TestUtcnow:
    """app.shared.time_utils.utcnow — monotonic bump behaviour.

    Deterministic alternative to relying on real same-microsecond collisions
    under load (which is how this branch is normally exercised, incidentally,
    by the rest of the suite hammering create_dt columns).
    """

    def test_bumps_forward_by_one_microsecond_on_collision(self, monkeypatch):
        """A prior-issued timestamp still ahead of the real clock forces the
        next call to return exactly one microsecond past it, not the real time."""
        future = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(milliseconds=10)
        monkeypatch.setattr(time_utils, "_last_issued", future)

        result = utcnow()

        assert result == future + timedelta(microseconds=1)

    def test_does_not_bump_past_the_max_drift_cap(self, monkeypatch):
        """A prior-issued timestamp already at the drift cap is not bumped
        further — utcnow returns the real (unbumped) clock instead."""
        far_future = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(seconds=5)
        monkeypatch.setattr(time_utils, "_last_issued", far_future)

        result = utcnow()

        assert result != far_future + timedelta(microseconds=1)

    def test_strictly_increasing_across_consecutive_calls(self):
        values = [utcnow() for _ in range(50)]
        assert values == sorted(values)
        assert len(set(values)) == len(values)


class TestUtcfromtimestamp:
    def test_converts_unix_timestamp_to_naive_utc_datetime(self):
        result = utcfromtimestamp(0)
        assert result == datetime(1970, 1, 1)
