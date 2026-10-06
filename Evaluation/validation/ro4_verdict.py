#!/usr/bin/env python3
"""Assign the three RO4 claim verdicts and derive the objective verdict.

Follows the pattern RO3 settled on. Every study writes its own provisional verdict
about its own evidence; this step reads those files and ``invariants.csv``, applies
the registered verdict logic of plan section 9.11 to each claim separately, and
writes ``verdict.json`` carrying a verdict per claim under ``metrics.claim_verdicts``
so a claim is never held to a verdict written for another.

* ``C-RQ-SAVE-GATE`` -- supported when no ``error`` or ``incomplete`` content was
  committed anywhere, every decision class holds its registered attempts, the
  gate's decision accuracy is 1.0 and the forged-verdict control was refused.
* ``C-RQ-VERSION-AUDIT`` -- supported when semantic recovery is 1.0, audit
  completeness is 1.0, and none of invariants 1-9 and 11 is violated across at
  least 100,000 transitions.
* ``C-RO4-RECOVERY`` -- supported when every refusal and forced failure leaves zero
  version-scoped rows, the chain has no gap or cycle, and the concurrent outcome
  matches the registered expectation.

An observed failure outranks an incomplete run. ``pending`` is for a shortened run
in which everything that ran passed. Unexpected 5xx responses, the audit-ordering
counts (invariants 12 and 13), the ``document_version_latest`` divergence count and
the NULL-user audit blind spot are reported and do not decide a verdict, because
none of the three clauses asserts anything about them.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import Any, Mapping

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.ro4 import OUTPUT_ROOT, write_ro4

RANK = {"not_supported": 0, "pending": 1, "partially_supported": 2, "supported": 3}
EVIDENCE = {
    "state_machine": "state_machine_runs.json",
    "gate": "validation_gate.json",
    "failures": "transaction_failures.json",
    "concurrency": "concurrent_saves.json",
}
CLAIM_INVARIANTS = ("I01", "I02", "I03", "I04", "I05", "I06", "I07", "I08", "I09", "I11")
REGISTERED_TRANSITIONS = 100_000


def weakest(*verdicts: str) -> str:
    return min(verdicts, key=lambda value: RANK.get(value, 1))


def read_evidence(root: Path) -> dict[str, dict[str, Any] | None]:
    result: dict[str, dict[str, Any] | None] = {}
    for key, name in EVIDENCE.items():
        path = root / name
        result[key] = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
    return result


def read_invariants(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def invariant_totals(rows: list[dict[str, str]]) -> dict[str, dict[str, int]]:
    totals: dict[str, dict[str, int]] = {}
    for row in rows:
        if row["kind"] != "invariant":
            continue
        slot = totals.setdefault(row["invariant"], {"checked": 0, "violations": 0, "observed": 0, "steps": 0})
        slot["checked"] += int(row["checked"] or 0)
        slot["violations"] += int(row["violations"] or 0)
        slot["observed"] += int(row["observed"] or 0)
        slot["steps"] += int(row["steps"] or 0)
    return totals


def control_failures(rows: list[dict[str, str]]) -> int:
    return sum(int(row["violations"] or 0) for row in rows if row["kind"] == "control")


def derive_verdicts(
    evidence: Mapping[str, Mapping[str, Any] | None], rows: list[dict[str, str]]
) -> tuple[dict[str, str], dict[str, Any]]:
    totals = invariant_totals(rows)
    have_invariants = bool(totals)
    transitions = totals.get("I01", {}).get("steps", 0)
    verdicts = {key: (item or {}).get("verdict", "pending") for key, item in evidence.items()}
    present = {key: item is not None for key, item in evidence.items()}

    def violations(*names: str) -> int:
        return sum(totals.get(name, {}).get("violations", 0) for name in names)

    recovery_checked = totals.get("I02", {}).get("checked", 0)
    recovery_rate = (
        1 - totals.get("I02", {}).get("violations", 0) / recovery_checked if recovery_checked else None
    )
    audit_checked = totals.get("I04", {}).get("checked", 0)
    audit_rate = (
        1 - totals.get("I04", {}).get("violations", 0) / audit_checked if audit_checked else None
    )
    controls_broken = control_failures(rows)

    # C-RQ-SAVE-GATE ----------------------------------------------------------
    if verdicts["gate"] == "not_supported" or violations("I08"):
        gate = "not_supported"
    elif not present["gate"] or not have_invariants or verdicts["gate"] == "pending":
        gate = "pending"
    else:
        gate = verdicts["gate"]

    # C-RQ-VERSION-AUDIT ------------------------------------------------------
    if verdicts["state_machine"] == "not_supported" or violations(*CLAIM_INVARIANTS) or controls_broken:
        version = "not_supported"
    elif not present["state_machine"] or not have_invariants:
        version = "pending"
    elif transitions < REGISTERED_TRANSITIONS:
        version = "pending"
    else:
        version = verdicts["state_machine"]

    # C-RO4-RECOVERY ----------------------------------------------------------
    if (
        weakest(verdicts["failures"], verdicts["concurrency"]) == "not_supported"
        or violations("I03", "I05")
    ):
        recovery = "not_supported"
    elif not present["failures"] or not present["concurrency"] or not have_invariants:
        recovery = "pending"
    else:
        recovery = weakest(verdicts["failures"], verdicts["concurrency"])

    claims = {"C-RQ-SAVE-GATE": gate, "C-RQ-VERSION-AUDIT": version, "C-RO4-RECOVERY": recovery}
    values = list(claims.values())
    if "not_supported" in values:
        objective = "not_supported"
    elif all(value == "supported" for value in values):
        objective = "supported"
    elif "pending" in values:
        objective = "pending"
    else:
        objective = "partially_supported"
    metrics = {
        "claim_verdicts": claims,
        "objective_verdict": objective,
        "transitions": transitions,
        "registered_transitions": REGISTERED_TRANSITIONS,
        "semantic_recovery_rate": recovery_rate,
        "audit_completeness": audit_rate,
        "invariant_totals": totals,
        "control_failures": controls_broken,
        "evidence_verdicts": verdicts,
        "audit_ordering_counts": {
            "invariant_12_versions_without_audit_in_state_machine": totals.get("I12", {}).get("observed", 0),
            "invariant_13_error_audit_rows": totals.get("I13", {}).get("observed", 0),
            "invariant_14_empty_or_legacy_commits": totals.get("I14", {}).get("observed", 0),
            "document_version_latest_divergences": totals.get("I10", {}).get("observed", 0),
        },
    }
    return claims, metrics


def main() -> int:
    evidence = read_evidence(OUTPUT_ROOT)
    rows = read_invariants(OUTPUT_ROOT / "invariants.csv")
    claims, metrics = derive_verdicts(evidence, rows)
    objective = metrics["objective_verdict"]
    limitations = [
        "Invariants 12 to 14 are registered consequences of the code, counted and not required to be zero.",
        "Tenant isolation is reported for the document and version endpoints exercised; the comparison routes "
        "are open to every standard user by design and are evaluated in RO5.",
    ]
    if objective == "pending":
        limitations.append("A claim is pending until every RO4 study has run over its registered population.")
    write_ro4("verdict.json", {"claims": claims, "evidence": {k: bool(v) for k, v in evidence.items()}}, metrics, objective, limitations)
    print("RO4 verdict: " + ", ".join(f"{claim}={verdict}" for claim, verdict in claims.items()) + f"; objective {objective}")
    return 1 if objective == "not_supported" else 0


if __name__ == "__main__":
    raise SystemExit(main())
