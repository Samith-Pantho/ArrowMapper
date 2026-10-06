"""Run logging and liveness for any study, in one format.

Every study logs lines of the form ``time | RO | study | details``, for example::

    2026-10-06T17:09:57+03:00 | RO3 | ro3_layer_ablation | stage writing_evidence

The RO column comes from the study's name. A study opens a log with ``run_logged``; whatever it
prints while the log is open becomes a line in the same format, on the console and in
``logs/<ro>/<study>.log``, and ``logs/<ro>/<study>.status.json`` is refreshed every 15 seconds.
From ``Evaluation/``::

    python -m validation.common.ro4_log            # every study that has logged
    python -m validation.common.ro4_log --ro 3     # one objective (1 to 5, or supporting)
    python -m validation.common.ro4_log --watch    # refresh until interrupted

The logs are not evidence, sit outside ``outputs/`` and are ignored by version control.
"""

from __future__ import annotations

from validation.common.ro4_log import (
    Every, Progress, current, eta_text, event, ro_label, run_logged, study_log, track,
)

__all__ = ["Every", "Progress", "current", "eta_text", "event", "ro_label", "run_logged", "study_log", "track"]
