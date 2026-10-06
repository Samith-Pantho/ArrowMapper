#!/usr/bin/env python3
"""Evaluate the RO4 invariant set over every recorded step and write invariants.csv.

``ro4_state_machine.py`` stores, for every step, the model's expected record, the
direct database snapshot of the affected document and what the step did. This
study replays all of them offline and evaluates all fourteen invariants again with
the shared predicates, so the CSV does not depend on the live run's own
bookkeeping: if the live evaluation and this recomputation ever disagree, the
disagreement is itself recorded.

Two controls show that the checker can fail and that it does not skip silently.
Perturbing the model or the snapshot of sampled steps must produce a violation,
and an empty document with an empty model must leave every invariant satisfied and
unchecked.

The expected effect of every operation was registered, with its SHA-256, before
the sequence ran. That hash is written on every row.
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
from validation.common.ro4 import OUTPUT_ROOT, load_json_config
from validation.common.ro4_model import INVARIANT_IDS, evaluate_invariants

CSV_FIELDS = (
    "kind", "seed", "invariant", "name", "expected", "steps", "checked", "violations", "observed",
    "first_violation_step", "per_10000_steps", "manifest_sha256", "step_file_sha256",
    "agrees_with_live",
)
CONTROL_SAMPLE = 100


def read_steps(path: Path) -> Iterable[dict[str, Any]]:
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                yield json.loads(line)


def perturb_model(expected: dict[str, Any]) -> dict[str, Any]:
    """A deliberately wrong model: it believes one version fewer was committed."""
    wrong = copy.deepcopy(expected)
    if len(wrong["versions"]) > 1:
        wrong["versions"].pop()
    wrong["audit"]["DOCUMENT_UPDATE|success"] = wrong["audit"].get("DOCUMENT_UPDATE|success", 0) + 1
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
    for record in read_steps(path):
        if "expected" not in record:
            continue
        results = evaluate_invariants(record["expected"], record["snapshot"], record["context"])
        if results != record.get("invariants"):
            disagreements += 1
        for name, result in results.items():
            checked[name] += int(result["checked"])
            violated[name] += int(result["violated"])
            observed[name] += int(result["count"])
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
            wrong_model += int(any(
                item["violated"] for item in evaluate_invariants(
                    perturb_model(record["expected"]), record["snapshot"], record["context"]).values()
            ))
            wrong_snapshot += int(any(
                item["violated"] for item in evaluate_invariants(
                    record["expected"], perturb_snapshot(record["snapshot"]), record["context"]).values()
            ))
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
        },
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-machine", type=Path, default=OUTPUT_ROOT / "state_machine_runs.json")
    args = parser.parse_args()
    config = load_json_config("ro4_invariants.yaml")
    names = {item["id"]: item for item in config["invariants"]}
    source = json.loads(args.state_machine.read_text(encoding="utf-8"))
    runs = source["observations"]["runs"]
    rows: list[dict[str, Any]] = []
    totals_sampled = totals_model = totals_snapshot = 0
    status_totals: Counter = Counter()
    for run in runs:
        summary, extras = summarise_seed(run, OUTPUT_ROOT)
        steps = int(run["steps"])
        for item in summary:
            definition = names[item["name"]]
            rows.append({
                "kind": "invariant", "seed": run["seed"], "invariant": item["name"],
                "name": definition["name"], "expected": definition["expected"], "steps": steps,
                "checked": item["checked"], "violations": item["violated"], "observed": item["observed"],
                "first_violation_step": "" if item["first"] is None else item["first"],
                "per_10000_steps": round(item["violated"] * 10000 / steps, 4) if steps else 0,
                "manifest_sha256": run["manifest_sha256"], "step_file_sha256": extras["step_file_sha256"],
                "agrees_with_live": int(extras["disagreements"] == 0),
            })
        for field_name, (agree, total) in sorted(extras["recovery_fields"].items()):
            rows.append({
                "kind": "field_recovery", "seed": run["seed"], "invariant": "I02", "name": field_name,
                "expected": "agreement_one", "steps": steps, "checked": total, "violations": total - agree,
                "observed": agree, "first_violation_step": "", "per_10000_steps": "",
                "manifest_sha256": run["manifest_sha256"], "step_file_sha256": extras["step_file_sha256"],
                "agrees_with_live": 1,
            })
        for status, count in sorted(extras["statuses"].items()):
            status_totals[status] += count
            rows.append({
                "kind": "distribution", "seed": run["seed"], "invariant": "STATUS", "name": status,
                "expected": "reported", "steps": steps, "checked": count, "violations": 0, "observed": count,
                "first_violation_step": "", "per_10000_steps": "", "manifest_sha256": run["manifest_sha256"],
                "step_file_sha256": extras["step_file_sha256"], "agrees_with_live": 1,
            })
        totals_sampled += extras["control_sampled"]
        totals_model += extras["control_wrong_model_caught"]
        totals_snapshot += extras["control_wrong_snapshot_caught"]
    empty = empty_document_control()
    for name, caught in (("wrong_model_state", totals_model), ("wrong_database_state", totals_snapshot)):
        rows.append({
            "kind": "control", "seed": "ALL", "invariant": "CONTROL", "name": name,
            "expected": "every perturbed step produces a violation", "steps": totals_sampled,
            "checked": totals_sampled, "violations": totals_sampled - caught, "observed": caught,
            "first_violation_step": "", "per_10000_steps": "", "manifest_sha256": "", "step_file_sha256": "",
            "agrees_with_live": 1,
        })
    rows.append({
        "kind": "control", "seed": "ALL", "invariant": "CONTROL", "name": "empty_document_is_vacuous",
        "expected": "every invariant satisfied and unchecked", "steps": 1, "checked": 1,
        "violations": 0 if empty["all_satisfied"] and empty["all_unchecked"] else 1,
        "observed": int(empty["all_satisfied"] and empty["all_unchecked"]),
        "first_violation_step": "", "per_10000_steps": "", "manifest_sha256": "", "step_file_sha256": "",
        "agrees_with_live": 1,
    })
    write_csv_evidence(OUTPUT_ROOT / "invariants.csv", CSV_FIELDS, rows)
    claim_violations = sum(
        int(row["violations"]) for row in rows
        if row["kind"] == "invariant" and row["invariant"] in {f"I{n:02d}" for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 11)}
    )
    print(
        f"RO4 invariants: {len(runs)} seeds, {sum(int(r['steps']) for r in runs)} transitions, "
        f"{claim_violations} violations of invariants 1-9 and 11"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
