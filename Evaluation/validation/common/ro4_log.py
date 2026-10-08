"""Run logging and liveness for the RO4 and RO5 studies.

An RO4 study can run for hours, and most of that time is spent inside a single
call that prints nothing: a template reinstall, a container restart, a wait for
the store to answer again. From the outside a healthy study and a hung one look
the same. This module makes the difference observable without touching the
evidence files.

Each study opens a ``StudyLog``. While it is open:

* every message is printed with a Helsinki-time timestamp and the study name, flushed at
  once so a pipe or a ``tee`` shows it as it happens;
* the same line is appended to ``logs/<ro>/<study>.log`` (``logs/ro4`` by default; the RO5
  studies pass ``logs/ro5`` through ``common/ro5_log.py``);
* ``logs/<ro>/<study>.status.json`` is rewritten atomically every few seconds by a
  background thread, whatever the study is doing. It records the process id, the
  state (``running``, ``finished`` or ``failed``), the current stage and progress,
  the last message, and when it was last refreshed.

A study is running when its state is ``running``, its process exists and its
heartbeat is recent. A ``running`` state with an old heartbeat means the process
died without saying so, or is wedged where even a thread cannot run. Ask with::

    python -m validation.common.ro4_log            # every logged study, RO4 and RO5
    python -m validation.common.ro4_log --ro 5     # only the RO5 studies
    python -m validation.common.ro4_log --watch    # refresh until interrupted

Nothing here is evidence. ``logs/`` is ignored by version control and is outside
``outputs/``, so a log can never change a hash or a verdict.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import socket
import sys
import threading
import time
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Iterator, Mapping, TextIO

from validation.common.evidence import write_json_atomic

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
LOG_BASE = PACKAGE_ROOT / "logs"
LOG_ROOT = LOG_BASE / "ro4"
HEARTBEAT_SECONDS = 15.0
# A heartbeat this many intervals old, with a live process, is reported as stalled.
STALL_INTERVALS = 4

# Every study logs the same four columns: time | RO | study | details. The RO column is taken from the
# study's name (``ro3_layer_ablation`` -> RO3, ``supporting_tenant_isolation`` -> SUPPORTING).
_RO_NAME = re.compile(r"^(ro\d+)_", re.IGNORECASE)


def ro_label(study: str) -> str:
    """The objective a study belongs to, as shown in the second column of its log."""
    match = _RO_NAME.match(study)
    if match:
        return match.group(1).upper()
    return "SUPPORTING" if study.lower().startswith("supporting_") else "-"


def ro_directory(study: str) -> str:
    """The folder under ``logs/`` a study writes to: ``ro3``, ``supporting``, or ``other``."""
    label = ro_label(study)
    return label.lower() if label != "-" else "other"


STATE_RUNNING = "running"
STATE_FINISHED = "finished"
STATE_FAILED = "failed"

_active: "StudyLog | None" = None
_active_lock = threading.Lock()


def _helsinki_zone() -> Any:
    """Europe/Helsinki, with its summer and winter offset; a fixed +03:00 if no time zone database is installed."""
    try:
        from zoneinfo import ZoneInfo

        return ZoneInfo("Europe/Helsinki")
    except Exception:  # no tzdata on this machine
        return timezone(timedelta(hours=3), "EEST")


HELSINKI = _helsinki_zone()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _stamp(moment: datetime) -> str:
    """Helsinki local time with its offset, e.g. ``2026-10-07T12:12:40+03:00``. A naive moment is taken as UTC."""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(HELSINKI).isoformat(timespec="seconds")


def _parse_stamp(text: str) -> datetime:
    """Read a stamp written by ``_stamp``, or an older UTC one ending in ``Z``."""
    moment = datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def _format_fields(fields: Mapping[str, Any]) -> str:
    return " ".join(f"{key}={value}" for key, value in fields.items())


class StudyLog:
    """One study's log file, console echo and liveness status."""

    def __init__(
        self, study: str, *, root: Path | None = None, heartbeat_seconds: float = HEARTBEAT_SECONDS,
        stream: TextIO | None = None, clock: Callable[[], datetime] = _now,
    ) -> None:
        # A sharded study runs once per worker, side by side. Each worker passes its number in the
        # environment so it gets a log and a status file of its own instead of overwriting the others.
        shard = os.environ.get("ARROWMAPPER_SHARD_ID", "").strip()
        if shard:
            study = f"{study}__w{shard}"
        self.study = study
        self.ro = ro_label(study)
        self.root = Path(root) if root is not None else LOG_BASE / ro_directory(study)
        self.heartbeat_seconds = heartbeat_seconds
        self.stream = stream if stream is not None else sys.stdout
        self.clock = clock
        self.log_path = self.root / f"{study}.log"
        self.status_path = self.root / f"{study}.status.json"
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._started = clock()
        self._stage = "starting"
        self._progress: dict[str, Any] = {}
        self._last_message = ""
        self._state = STATE_RUNNING
        self._outcome: dict[str, Any] = {}
        self._finished: datetime | None = None
        self._handle: TextIO | None = None

    # ----- lifecycle ---------------------------------------------------------

    def __enter__(self) -> "StudyLog":
        global _active
        self.root.mkdir(parents=True, exist_ok=True)
        try:
            self._handle = self.log_path.open("a", encoding="utf-8", newline="\n")
        except OSError:
            self._handle = None
        with _active_lock:
            _active = self
        # Whatever a study prints becomes a log line in the same format, so no print needs rewriting.
        self._saved_streams = (sys.stdout, sys.stderr)
        sys.stdout, sys.stderr = _LineSink(self, ""), _LineSink(self, "stderr: ")
        self.info(f"started (pid {os.getpid()}, heartbeat every {self.heartbeat_seconds:g}s)")
        self.write_status()
        self._thread = threading.Thread(target=self._beat, name=f"{self.study}-heartbeat", daemon=True)
        self._thread.start()
        return self

    def __exit__(self, exc_type: Any, exc: BaseException | None, tb: Any) -> bool:
        global _active
        if exc is not None and not isinstance(exc, SystemExit):
            self._state = STATE_FAILED
            self._outcome = {"error": f"{type(exc).__name__}: {exc}"}
            self.info("FAILED: " + "".join(traceback.format_exception_only(type(exc), exc)).strip())
        elif isinstance(exc, SystemExit) and exc.code not in (0, None):
            self._state = STATE_FAILED
            self._outcome = {"exit": str(exc.code)}
            self.info(f"stopped with exit {exc.code}")
        elif self._state == STATE_RUNNING:
            self._state = STATE_FINISHED
        self._finished = self.clock()
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
        for sink in (sys.stdout, sys.stderr):
            if isinstance(sink, _LineSink):
                sink.flush_partial()
        elapsed = (self._finished - self._started).total_seconds()
        self.info(f"{self._state} after {elapsed:.0f}s" + (f" ({_format_fields(self._outcome)})" if self._outcome else ""))
        self.write_status()
        saved = getattr(self, "_saved_streams", None)
        if saved is not None:
            sys.stdout, sys.stderr = saved
        with _active_lock:
            if _active is self:
                _active = None
        if self._handle is not None:
            self._handle.close()
        return False

    def finish(self, exit_code: int, verdict: str | None = None) -> None:
        """Record how the study ended; a non-zero exit is a failed state."""
        self._outcome = {"exit_code": exit_code, **({"verdict": verdict} if verdict else {})}
        self._state = STATE_FINISHED if exit_code == 0 else STATE_FAILED

    # ----- reporting -----------------------------------------------------------

    def info(self, message: str, **fields: Any) -> None:
        text = message + (f" | {_format_fields(fields)}" if fields else "")
        line = f"{_stamp(self.clock())} | {self.ro} | {self.study} | {text}"
        with self._lock:
            self._last_message = text
            try:
                print(line, file=self.stream, flush=True)
            except (OSError, ValueError):
                pass
            if self._handle is not None:
                try:
                    self._handle.write(line + "\n")
                    self._handle.flush()
                except OSError:
                    pass

    def stage(self, name: str, **progress: Any) -> None:
        """Name what the study is doing now, with its counters, and say so."""
        with self._lock:
            self._stage = name
            self._progress = dict(progress)
        self.info(f"stage {name}", **progress)
        self.write_status()

    def progress(self, **progress: Any) -> None:
        """Update the counters shown in the status file without printing a line."""
        with self._lock:
            self._progress.update(progress)

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            now = self.clock()
            return {
                "study": self.study, "ro": self.ro, "pid": os.getpid(), "host": socket.gethostname(),
                "state": self._state, "stage": self._stage, "progress": dict(self._progress),
                "last_message": self._last_message, "started_at": _stamp(self._started),
                "updated_at": _stamp(now), "heartbeat_seconds": self.heartbeat_seconds,
                "elapsed_seconds": round(((self._finished or now) - self._started).total_seconds(), 1),
                "finished_at": _stamp(self._finished) if self._finished else None,
                "outcome": dict(self._outcome),
            }

    def write_status(self) -> None:
        try:
            write_json_atomic(self.status_path, self.snapshot(), retries=2)
        except OSError:
            pass  # a status file that cannot be written must never stop a study

    def _beat(self) -> None:
        while not self._stop.wait(self.heartbeat_seconds):
            self.write_status()


class _LineSink:
    """A text stream that turns each complete line written to it into a log line of its study."""

    def __init__(self, log: "StudyLog", prefix: str) -> None:
        self.log, self.prefix = log, prefix
        self._buffer = ""
        self._lock = threading.Lock()

    def write(self, text: str) -> int:
        with self._lock:
            self._buffer += text.replace("\r\n", "\n").replace("\r", "\n")
            *lines, self._buffer = self._buffer.split("\n")
        for line in lines:
            if line.strip():
                self.log.info(self.prefix + line.rstrip())
        return len(text)

    def flush_partial(self) -> None:
        with self._lock:
            rest, self._buffer = self._buffer, ""
        if rest.strip():
            self.log.info(self.prefix + rest.rstrip())

    def flush(self) -> None:
        return None

    def isatty(self) -> bool:
        return False

    def writable(self) -> bool:
        return True

    @property
    def encoding(self) -> str:
        return "utf-8"


# A unit test that drives study code without a study log open can switch the echo off.
FALLBACK_ECHO = True


class _ConsoleLog:
    """What ``event`` falls back to when no study is open, as in a unit test."""

    def info(self, message: str, **fields: Any) -> None:
        if not FALLBACK_ECHO:
            return
        text = message + (f" | {_format_fields(fields)}" if fields else "")
        print(f"{_stamp(_now())} | - | - | {text}", flush=True)

    def stage(self, name: str, **progress: Any) -> None:
        self.info(f"stage {name}", **progress)

    def progress(self, **progress: Any) -> None:
        return None


def current() -> "StudyLog | _ConsoleLog":
    with _active_lock:
        return _active if _active is not None else _ConsoleLog()


def event(message: str, **fields: Any) -> None:
    """Log one line to whichever study is open (shared helpers use this)."""
    current().info(message, **fields)


def study_log(study: str, **kwargs: Any) -> StudyLog:
    return StudyLog(study, **kwargs)


def run_logged(study: str, body: Callable[[], int], **kwargs: Any) -> int:
    """Run ``body`` inside a study log and record its exit code."""
    with StudyLog(study, **kwargs) as log:
        code = body()
        log.finish(int(code))
        return code


class Every:
    """Fires once per ``interval`` seconds, so a hot loop can log without flooding."""

    def __init__(self, interval: float, clock: Callable[[], float] = time.monotonic) -> None:
        self.interval, self.clock = interval, clock
        self._last = clock()

    def due(self) -> bool:
        now = self.clock()
        if now - self._last >= self.interval:
            self._last = now
            return True
        return False


class Progress:
    """Counts items of one long loop and logs ``label: done/total`` at every ``every`` items.

    A study that handles more than a hundred items, or runs for minutes, uses one of these so the log
    shows how far it has got. A line is written each time the count crosses a multiple of ``every``,
    when the last item is done, and, for slow items, after ``seconds`` without one. Safe to call from
    several threads.
    """

    def __init__(
        self, label: str, total: int | None = None, *, every: int = 100, seconds: float = 60.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.label, self.total, self.every = label, total, max(1, every)
        self.clock, self.seconds = clock, seconds
        self.done = 0
        self._started = self._last = clock()
        self._lock = threading.Lock()

    def step(self, count: int = 1, **fields: Any) -> int:
        with self._lock:
            before, self.done = self.done, self.done + count
            now = self.clock()
            due = (
                self.done // self.every > before // self.every
                or (self.total is not None and self.done >= self.total > before)
                or now - self._last >= self.seconds
            )
            if due:
                self._last = now
            done = self.done
        if due:
            of = f"/{self.total}" if self.total is not None else ""
            percent = f" ({100 * done / self.total:.0f}%)" if self.total else ""
            tail = {"eta": eta_text(done, self.total, self._started, self.clock)} if self.total else {}
            current().progress(**{self.label: f"{done}{of}"})
            event(f"{self.label}: {done}{of}{percent}", **tail, **fields)
        return done


def track(iterable: Iterable[Any], label: str, total: int | None = None, *, every: int = 100, **kwargs: Any) -> Iterator[Any]:
    """Yield the items of ``iterable`` and log progress every ``every`` of them (see ``Progress``)."""
    if total is None:
        try:
            total = len(iterable)  # type: ignore[arg-type]
        except TypeError:
            total = None
    progress = Progress(label, total, every=every, **kwargs)
    for item in iterable:
        yield item
        progress.step()


def eta_text(done: int, total: int, started: float, clock: Callable[[], float] = time.monotonic) -> str:
    """A rough time-left estimate from the pace so far."""
    if done <= 0 or total <= done:
        return "eta 0s" if total <= done else "eta unknown"
    remaining = (clock() - started) / done * (total - done)
    return f"eta {int(remaining // 60)}m{int(remaining % 60):02d}s"


# --------------------------------------------------------------------------
# Asking whether a study is running
# --------------------------------------------------------------------------

def process_exists(pid: int) -> bool:
    """Whether a process with this id exists, without ever signalling it."""
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes

        process_query_limited = 0x1000
        still_active = 259
        kernel = ctypes.windll.kernel32  # type: ignore[attr-defined]
        handle = kernel.OpenProcess(process_query_limited, False, pid)
        if not handle:
            return False
        try:
            code = ctypes.c_ulong()
            return bool(kernel.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == still_active
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def classify_status(
    status: Mapping[str, Any], *, now: datetime | None = None,
    exists: Callable[[int], bool] = process_exists,
) -> tuple[str, str]:
    """Say whether a study is running, stalled, gone, finished or failed, and why."""
    now = now or _now()
    state = status.get("state")
    if state == STATE_FINISHED:
        return "finished", f"finished at {status.get('finished_at')}"
    if state == STATE_FAILED:
        return "failed", f"failed: {status.get('outcome')}"
    interval = float(status.get("heartbeat_seconds") or HEARTBEAT_SECONDS)
    try:
        updated = _parse_stamp(str(status["updated_at"]))
    except (KeyError, ValueError):
        return "unknown", "no readable heartbeat"
    age = (now - updated).total_seconds()
    same_host = status.get("host") == socket.gethostname()
    alive = exists(int(status.get("pid") or 0)) if same_host else None
    if alive is False:
        return "dead", f"process {status.get('pid')} is gone; last heartbeat {age:.0f}s ago, no final state written"
    if age > STALL_INTERVALS * interval:
        return "stalled", f"no heartbeat for {age:.0f}s (expected every {interval:g}s)"
    return "running", f"heartbeat {age:.0f}s ago"


def read_statuses(root: Path | None = None, ro: str | None = None) -> list[dict[str, Any]]:
    """Every status file under ``root``, or under ``logs/*/`` (optionally one objective's).

    ``ro`` is an objective number or ``supporting``, which logs under its own name
    rather than under ``roN``.
    """
    if root is not None:
        paths = sorted(Path(root).glob("*.status.json"))
    else:
        pattern = "*" if not ro else (ro if ro.isalpha() else f"ro{ro}")
        paths = sorted(LOG_BASE.glob(f"{pattern}/*.status.json"))
    result = []
    for path in paths:
        try:
            result.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return result


def render_statuses(statuses: list[dict[str, Any]], *, now: datetime | None = None) -> Iterator[str]:
    if not statuses:
        yield f"No study has logged yet under {LOG_BASE}."
        return
    for status in statuses:
        verdict, reason = classify_status(status, now=now)
        progress = _format_fields(status.get("progress") or {})
        yield (
            f"{status.get('ro') or ro_label(status['study']):<10} {status['study']:<40} {verdict.upper():<9} stage={status.get('stage')} "
            f"{progress} elapsed={status.get('elapsed_seconds')}s | {reason}"
        )
        if status.get("last_message"):
            yield f"{'':<51} last: {status['last_message']}"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Report whether each logged study (RO1 to RO5 and supporting) is running."
    )
    parser.add_argument(
        "--ro", choices=("1", "2", "3", "4", "5", "supporting"), default=None,
        help="only the studies of this objective",
    )
    parser.add_argument("--watch", action="store_true", help="refresh every few seconds until interrupted")
    parser.add_argument("--every", type=float, default=5.0)
    parser.add_argument("--root", type=Path, default=None)
    args = parser.parse_args()
    while True:
        statuses = read_statuses(args.root, args.ro)
        for line in render_statuses(statuses):
            print(line)
        running = [s for s in statuses if classify_status(s)[0] == "running"]
        if not args.watch:
            return 0 if running else 1
        print("-" * 60, flush=True)
        try:
            time.sleep(args.every)
        except KeyboardInterrupt:
            return 0


if __name__ == "__main__":
    raise SystemExit(main())
