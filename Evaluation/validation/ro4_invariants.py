#!/usr/bin/env python3
"""Evaluate the RO4 invariant set over every recorded step and write invariants.csv.

``ro4_state_machine.py`` stores, for every step, the model's expected record, the
direct database snapshot of the affected document and what the step did. This
study replays all of them offline and evaluates all fourteen invariants again with
the shared predicates, so the CSV does not depend on the live run's own
bookkeeping: if the live evaluation and this recomputation ever disagree, the
disagreement is itself recorded.

Two controls show that the checker can fail and that it does not skip silently.
Perturbing the model or the snapshot of sampled steps must produce a violation
*on every sampled step*, and an empty document with an empty model must leave every
invariant satisfied and unchecked. The perturbation is built so that every sampled
step has at least two invariants able to see it (see ``perturb_model``), and the
rows of kind ``control_sensitivity`` record which invariants fired, so a control
that only ever exercised one invariant cannot pass for a control of the whole set.

Invariants 10, 12, 13 and 14 report a state of one document at one step. Their
``observed`` column is the number of *new events* (the increase of that state
between two snapshots of the same document), not the state summed over steps.

The expected effect of every operation was registered, with its SHA-256, before
the sequence ran. That hash is written on every row.

There is no separate verdict step. Like every other study, this one writes its own
evidence with its own verdict: ``invariant_checks.json`` carries the verdict of what
the invariant table shows, for each claim it speaks about, under
``metrics.claim_verdicts``. ``claim_traceability.py`` then takes each claim's verdict
as the weakest of the evidence files it rests on, so the state machine, the gate, the
failure injections and the concurrent saves are never re-judged here.

* ``C-RQ-SAVE-GATE`` -- not supported when invariant 8 is violated anywhere.
* ``C-RQ-VERSION-AUDIT`` -- not supported when any of invariants 1-9 and 11 is
  violated (which includes semantic recovery below 1.0 and audit completeness below
  1.0). Otherwise pending when a checker control missed, when a live evaluation
  disagrees with its offline replay, or when fewer than 10,000 transitions were
  examined: none of those says anything about the application, only that the
  checker or the run cannot yet be relied on. Otherwise supported.
* ``C-RO4-RECOVERY`` -- not supported when the chain (invariant 3) or the refusal
  rule (invariant 5) is violated.

Audit-ordering event counts (invariants 10 and 12 to 14), the NULL-user audit blind
spot and the descriptive Wilson intervals are reported and decide nothing.
"""

from __future__ import annotations

import argparse
import copy
import gzip
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.evidence import sha256_file, write_csv_evidence
from validation.common.metrics import wilson_interval
from validation.common.ro4 import OUTPUT_ROOT, load_json_config, write_ro4
from validation.common.ro4_log import current, event, run_logged, track
from validation.common.ro4_model import (
    AUDIT_ERROR, AUDIT_SUCCESS, INVARIANT_IDS, EventCounter, evaluate_invariants,
)

CSV_FIELDS = (
    "kind", "seed", "invariant", "name", "expected", "steps", "checked", "violations", "observed",
    "first_violation_step", "per_1000_steps", "manifest_sha256", "step_file_sha256",
    "agrees_with_live",
)
CONTROL_SAMPLE = 100
CLAIM_INVARIANTS = tuple(f"I{n:02d}" for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 11))
REGISTERED_TRANSITIONS = 10_000
RANK = {"not_supported": 0, "pending": 1, "partially_supported": 2, "supported": 3}


def read_steps(path: Path) -> Iterable[dict[str, Any]]:
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                yield json.loads(line)


def perturb_model(expected: dict[str, Any]) -> dict[str, Any]:
    """A deliberately wrong model that every sampled step's invariants can see.

    It believes one version fewer was committed, believes the unvalidated first
    version passed the gate, and expects one more success audit row and one more
    error audit row than were written. The status change matters: invariant 9
    examines only versions the model says passed or warned, so a perturbation that
    left no such version would be invisible to it. The error-count change is read
    by invariant 13 whenever the document has a history, which every sampled step
    has. So the perturbation reaches I09 and I13 on every step, and a miss means
    the checker is blind, not that the sample was unlucky.
    """
    wrong = copy.deepcopy(expected)
    if len(wrong["versions"]) > 1:
        wrong["versions"].pop()
    if wrong["versions"]:
        wrong["versions"][0]["status"] = "pass"
    wrong["audit"][AUDIT_SUCCESS] = wrong["audit"].get(AUDIT_SUCCESS, 0) + 1
    wrong["audit"][AUDIT_ERROR] = wrong["audit"].get(AUDIT_ERROR, 0) + 1
    return wrong


def perturb_snapshot(snapshot: dict[str, Any]) -> dict[str, Any]:
    """A deliberately wrong database: its newest history row is missing."""
    wrong = copy.deepcopy(snapshot)
    if wrong["history"]:
        wrong["history"].pop()
    return wrong


def empty_document_control() -> dict[str, Any]:
    expected = {"document_id": "empty", "owner_company": "none", "active": True, "versions": [], "audit": {}}
    snapshot = {"document": {}, "history": [], "audit": {}, "owner_company_id": None}
    results = evaluate_invariants(expected, snapshot, {})
    return {
        "all_satisfied": not any(item["violated"] for item in results.values()),
        "all_unchecked": not any(item["checked"] for item in results.values()),
    }


def summarise_seed(run: dict[str, Any], steps_root: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    path = steps_root / run["step_file"]
    if not path.is_file():
        raise RuntimeError(f"step file is missing: {path}")
    actual_hash = sha256_file(path)
    if actual_hash != run["step_file_sha256"]:
        raise RuntimeError(f"step file {path.name} no longer matches the hash recorded by the state machine")
    checked: Counter = Counter()
    violated: Counter = Counter()
    observed: Counter = Counter()
    first: dict[str, int] = {}
    disagreements = 0
    recovery_fields: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    recovery_checked = recovery_equal = order_kept = 0
    last_snapshot: dict[str, dict[str, Any]] = {}
    wrong_model = wrong_snapshot = sampled = 0
    model_fired: Counter = Counter()
    snapshot_fired: Counter = Counter()
    events = EventCounter()
    for record in track(read_steps(path), f"seed {run['seed']}: steps replayed", total=int(run["steps"])):
        if "expected" not in record:
            continue
        results = evaluate_invariants(record["expected"], record["snapshot"], record["context"])
        if results != record.get("invariants"):
            disagreements += 1
        for name, result in results.items():
            checked[name] += int(result["checked"])
            violated[name] += int(result["violated"])
            observed[name] += events.observe(record["document_id"], name, result["count"])
            if result["violated"]:
                first.setdefault(name, record["step"])
        recovery = record["context"].get("recovery")
        if recovery is not None:
            recovery_checked += 1
            recovery_equal += int(recovery["equal"])
            order_kept += int(recovery["order_preserved"])
            for field_name, (agree, total) in recovery["field_agreement"].items():
                recovery_fields[field_name][0] += agree
                recovery_fields[field_name][1] += total
        last_snapshot[record["document_id"]] = record["snapshot"]
        if sampled < CONTROL_SAMPLE and len(record["expected"]["versions"]) > 1 and record["snapshot"]["history"]:
            sampled += 1
            by_model = {
                name for name, item in evaluate_invariants(
                    perturb_model(record["expected"]), record["snapshot"], record["context"]).items()
                if item["violated"]
            }
            by_snapshot = {
                name for name, item in evaluate_invariants(
                    record["expected"], perturb_snapshot(record["snapshot"]), record["context"]).items()
                if item["violated"]
            }
            wrong_model += int(bool(by_model))
            wrong_snapshot += int(bool(by_snapshot))
            model_fired.update(by_model)
            snapshot_fired.update(by_snapshot)
    statuses: Counter = Counter()
    for snapshot in last_snapshot.values():
        for row in snapshot["history"]:
            statuses[row["status"]] += 1
    return (
        [
            {"name": name, "checked": checked[name], "violated": violated[name], "observed": observed[name],
             "first": first.get(name)} for name in INVARIANT_IDS
        ],
        {
            "disagreements": disagreements, "recovery_checked": recovery_checked,
            "recovery_equal": recovery_equal, "order_preserved": order_kept,
            "recovery_fields": dict(recovery_fields), "statuses": dict(statuses),
            "control_sampled": sampled, "control_wrong_model_caught": wrong_model,
            "control_wrong_snapshot_caught": wrong_snapshot, "step_file_sha256": actual_hash,
            "control_model_fired": dict(model_fired), "control_snapshot_fired": dict(snapshot_fired),
        },
    )


def weakest(*verdicts: str) -> str:
    return min(verdicts, key=lambda value: RANK.get(value, 1))


def invariant_totals(rows: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    totals: dict[str, dict[str, int]] = {}
    for row in rows:
        if row["kind"] != "invariant":
            continue
        slot = totals.setdefault(row["invariant"], {"checked": 0, "violations": 0, "observed": 0, "steps": 0})
        for key in slot:
            slot[key] += int(row[key] or 0)
    return totals


def control_failures(rows: list[dict[str, Any]]) -> int:
    """Checker-control misses. ``control_sensitivity`` rows only report and never count."""
    return sum(int(row["violations"] or 0) for row in rows if row["kind"] == "control")


def replay_disagreements(rows: list[dict[str, Any]]) -> int:
    """Invariant rows whose live evaluation and offline recomputation disagreed."""
    return sum(1 for row in rows if row["kind"] == "invariant" and int(row.get("agrees_with_live", 1)) == 0)


def descriptive_interval(successes: int, total: int) -> list[float] | None:
    """A Wilson 95% interval for a rate. Descriptive: the steps share fixtures and are not independent draws."""
    if total <= 0:
        return None
    low, high = wilson_interval(successes, total)
    return [round(low, 6), round(high, 6)]


def derive_checks(
    rows: list[dict[str, Any]], state_machine: dict[str, Any] | None = None,
) -> tuple[dict[str, str], dict[str, Any], list[str]]:
    """Per-claim verdicts and the reported metrics, from the invariant table alone."""
    totals = invariant_totals(rows)
    transitions = totals.get("I01", {}).get("steps", 0)
    controls_broken = control_failures(rows)
    disagreements = replay_disagreements(rows)

    def violations(*names: str) -> int:
        return sum(totals.get(name, {}).get("violations", 0) for name in names)

    recovery_checked = totals.get("I02", {}).get("checked", 0)
    audit_checked = totals.get("I04", {}).get("checked", 0)
    if not totals:
        version = "pending"
    elif violations(*CLAIM_INVARIANTS):
        version = "not_supported"
    elif controls_broken or disagreements or transitions < REGISTERED_TRANSITIONS:
        version = "pending"
    else:
        version = "supported"
    claims = {
        "C-RQ-SAVE-GATE": "not_supported" if violations("I08") else ("supported" if totals else "pending"),
        "C-RQ-VERSION-AUDIT": version,
        "C-RO4-RECOVERY": "not_supported" if violations("I03", "I05") else ("supported" if totals else "pending"),
    }
    audit_api = ((state_machine or {}).get("metrics") or {}).get("audit_api")
    metrics = {
        "claim_verdicts": claims,
        "transitions": transitions,
        "registered_transitions": REGISTERED_TRANSITIONS,
        "invariant_totals": totals,
        "semantic_recovery_rate": 1 - violations("I02") / recovery_checked if recovery_checked else None,
        "audit_completeness": 1 - violations("I04") / audit_checked if audit_checked else None,
        "semantic_recovery_wilson_95": descriptive_interval(recovery_checked - violations("I02"), recovery_checked),
        "audit_completeness_wilson_95": descriptive_interval(audit_checked - violations("I04"), audit_checked),
        "control_failures": controls_broken,
        "replay_disagreements": disagreements,
        "audit_ordering_counts": {
            "measure": "new events: the increase of a document's state between two snapshots, not a state summed over steps",
            "invariant_12_versions_without_audit_events_in_state_machine": totals.get("I12", {}).get("observed", 0),
            "invariant_13_forced_failure_events": totals.get("I13", {}).get("observed", 0),
            "invariant_14_empty_or_legacy_commit_events": totals.get("I14", {}).get("observed", 0),
            "document_version_latest_divergence_events": totals.get("I10", {}).get("observed", 0),
        },
        "audit_api": audit_api,
    }
    limitations = [
        "Invariants 12 to 14 are registered consequences of the code, counted as events and not required to be zero.",
        "Tenant isolation is reported for the document, version and audit-list endpoints exercised; the comparison "
        "routes are open to every standard user by design and are evaluated in RO5.",
        "This file speaks only for what the invariant table shows. The gate, the failure injections and the "
        "concurrent saves carry their own verdicts, and a claim takes the weakest of them (claim_traceability.py).",
    ]
    if transitions < REGISTERED_TRANSITIONS:
        limitations.append(f"Only {transitions} of the registered {REGISTERED_TRANSITIONS} transitions were examined.")
    if controls_broken:
        limitations.append(
            f"{controls_broken} checker-control miss(es): the checker was not shown capable of failing on every "
            "sampled step, so no invariant result is accepted as support."
        )
    if disagreements:
        limitations.append(
            f"{disagreements} invariant row(s) where the live evaluation and the offline recomputation disagree: "
            "the recorded evidence cannot be trusted until the cause is found."
        )
    if audit_api:
        limitations.append(
            f"The audit list endpoint was probed {audit_api.get('probes', 0)} times as the administrator, the owner "
            f"and the other tenant: {audit_api.get('null_user_id_rows', 0)} of {audit_api.get('database_rows', 0)} "
            f"audit rows had a NULL user_id (invisible to every standard user), the owner could not see "
            f"{audit_api.get('owner_hidden', 0)} rows, and the other tenant saw {audit_api.get('other_visible', 0)}."
        )
    else:
        limitations.append("The audit list endpoint was not probed, so the NULL-user_id blind spot is unmeasured.")
    return claims, metrics, limitations


def main() -> int:
    return run_logged("ro4_invariants", _main)


def _main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-machine", type=Path, default=OUTPUT_ROOT / "state_machine_runs.json")
    args = parser.parse_args()
    log = current()
    log.stage("loading_state_machine_evidence")
    config = load_json_config("ro4_invariants.yaml")
    names = {item["id"]: item for item in config["invariants"]}
    source = json.loads(args.state_machine.read_text(encoding="utf-8"))
    runs = source["observations"]["runs"]
    rows: list[dict[str, Any]] = []
    totals_sampled = totals_model = totals_snapshot = 0
    fired_model: Counter = Counter()
    fired_snapshot: Counter = Counter()
    status_totals: Counter = Counter()
    for position, run in enumerate(runs, start=1):
        log.stage("replaying_seed", seed=run["seed"], seed_number=f"{position}/{len(runs)}", steps=run["steps"])
        summary, extras = summarise_seed(run, OUTPUT_ROOT)
        event(
            "seed replayed", seed=run["seed"], disagreements_with_live=extras["disagreements"],
            control_sampled=extras["control_sampled"],
            model_caught=extras["control_wrong_model_caught"],
            snapshot_caught=extras["control_wrong_snapshot_caught"],
        )
        steps = int(run["steps"])
        for item in summary:
            definition = names[item["name"]]
            rows.append({
                "kind": "invariant", "seed": run["seed"], "invariant": item["name"],
                "name": definition["name"], "expected": definition["expected"], "steps": steps,
                "checked": item["checked"], "violations": item["violated"], "observed": item["observed"],
                "first_violation_step": "" if item["first"] is None else item["first"],
                "per_1000_steps": round(item["violated"] * 1000 / steps, 4) if steps else 0,
                "manifest_sha256": run["manifest_sha256"], "step_file_sha256": extras["step_file_sha256"],
                "agrees_with_live": int(extras["disagreements"] == 0),
            })
        for field_name, (agree, total) in sorted(extras["recovery_fields"].items()):
            rows.append({
                "kind": "field_recovery", "seed": run["seed"], "invariant": "I02", "name": field_name,
                "expected": "agreement_one", "steps": steps, "checked": total, "violations": total - agree,
                "observed": agree, "first_violation_step": "", "per_1000_steps": "",
                "manifest_sha256": run["manifest_sha256"], "step_file_sha256": extras["step_file_sha256"],
                "agrees_with_live": 1,
            })
        for status, count in sorted(extras["statuses"].items()):
            status_totals[status] += count
            rows.append({
                "kind": "distribution", "seed": run["seed"], "invariant": "STATUS", "name": status,
                "expected": "reported", "steps": steps, "checked": count, "violations": 0, "observed": count,
                "first_violation_step": "", "per_1000_steps": "", "manifest_sha256": run["manifest_sha256"],
                "step_file_sha256": extras["step_file_sha256"], "agrees_with_live": 1,
            })
        totals_sampled += extras["control_sampled"]
        totals_model += extras["control_wrong_model_caught"]
        totals_snapshot += extras["control_wrong_snapshot_caught"]
        fired_model.update(extras["control_model_fired"])
        fired_snapshot.update(extras["control_snapshot_fired"])
    log.stage("writing_invariants_csv")
    empty = empty_document_control()
    for name, caught in (("wrong_model_state", totals_model), ("wrong_database_state", totals_snapshot)):
        rows.append({
            "kind": "control", "seed": "ALL", "invariant": "CONTROL", "name": name,
            "expected": "every perturbed step produces a violation", "steps": totals_sampled,
            "checked": totals_sampled, "violations": totals_sampled - caught, "observed": caught,
            "first_violation_step": "", "per_1000_steps": "", "manifest_sha256": "", "step_file_sha256": "",
            "agrees_with_live": 1,
        })
    for name, fired in (("wrong_model_state", fired_model), ("wrong_database_state", fired_snapshot)):
        for invariant in INVARIANT_IDS:
            rows.append({
                "kind": "control_sensitivity", "seed": "ALL", "invariant": invariant, "name": name,
                "expected": "reported: sampled steps on which this invariant fired", "steps": totals_sampled,
                "checked": totals_sampled, "violations": 0, "observed": fired.get(invariant, 0),
                "first_violation_step": "", "per_1000_steps": "", "manifest_sha256": "", "step_file_sha256": "",
                "agrees_with_live": 1,
            })
    rows.append({
        "kind": "control", "seed": "ALL", "invariant": "CONTROL", "name": "empty_document_is_vacuous",
        "expected": "every invariant satisfied and unchecked", "steps": 1, "checked": 1,
        "violations": 0 if empty["all_satisfied"] and empty["all_unchecked"] else 1,
        "observed": int(empty["all_satisfied"] and empty["all_unchecked"]),
        "first_violation_step": "", "per_1000_steps": "", "manifest_sha256": "", "step_file_sha256": "",
        "agrees_with_live": 1,
    })
    write_csv_evidence(OUTPUT_ROOT / "invariants.csv", CSV_FIELDS, rows)
    claim_violations = sum(
        int(row["violations"]) for row in rows
        if row["kind"] == "invariant" and row["invariant"] in {f"I{n:02d}" for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 11)}
    )
    control_misses = (totals_sampled - totals_model) + (totals_sampled - totals_snapshot) + (
        0 if empty["all_satisfied"] and empty["all_unchecked"] else 1
    )
    log.stage("writing_invariant_checks")
    claims, metrics, limitations = derive_checks(rows, source)
    verdict = weakest(*claims.values())
    write_ro4(
        "invariant_checks.json",
        {"claims_spoken_for": sorted(claims), "per_seed_rows": len(rows)},
        metrics, verdict, limitations,
    )
    event(
        "done", seeds=len(runs), transitions=sum(int(r["steps"]) for r in runs),
        verdict=verdict, **{claim: value for claim, value in claims.items()},
        violations_1_to_9_and_11=claim_violations, control_misses=control_misses,
        wrong_model_caught=f"{totals_model}/{totals_sampled}", wrong_database_caught=f"{totals_snapshot}/{totals_sampled}",
        model_perturbation_reached=dict(fired_model),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
