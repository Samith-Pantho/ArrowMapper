"""Run logging and liveness for the supporting studies.

The supporting studies use the same log and heartbeat as RO4 and RO5
(``common/ro4_log.py``), written under ``logs/supporting/`` so no two objectives
share a status file. A study opens one with ``run_logged``; the shared helpers
log through ``event``. From ``Evaluation/``::

    python -m validation.common.ro4_log --ro supporting
    python -m validation.common.ro4_log --ro supporting --watch

The logs are not evidence, sit outside ``outputs/`` and are ignored by version control.
"""

from __future__ import annotations

from typing import Any, Callable

from validation.common import ro4_log
from validation.common.ro4_log import Every, Progress, current, eta_text, event, track

LOG_ROOT = ro4_log.LOG_BASE / "supporting"

__all__ = ["Every", "LOG_ROOT", "Progress", "current", "eta_text", "event", "run_logged", "study_log", "track"]


def study_log(study: str, **kwargs: Any) -> ro4_log.StudyLog:
    kwargs.setdefault("root", LOG_ROOT)
    return ro4_log.StudyLog(study, **kwargs)


def run_logged(study: str, body: Callable[[], int], **kwargs: Any) -> int:
    """Run ``body`` inside a supporting study log and record its exit code."""
    with study_log(study, **kwargs) as log:
        code = body()
        log.finish(int(code))
        return code
