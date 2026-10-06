#!/usr/bin/env python3
"""Compute leave-one-layer-out RO3 results from stored production responses."""

from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.evidence import write_csv_evidence
from validation.common.ro3 import CONDITIONS, LAYERS, ViolationTuple, recompute_status


OUTPUT_ROOT = PACKAGE_ROOT / "outputs" / "ro3"


SEVERITY_RANK = {"warning": 1, "error": 2}


def _tuples(value: str) -> set[ViolationTuple]:
    return {ViolationTuple(**item) for item in json.loads(value or "[]")}


def _location(item: ViolationTuple) -> tuple[str, str, str]:
    return item.section_id, item.row_id, item.field


def ablation_effect(
    incremental: set[ViolationTuple], actual: set[ViolationTuple], removed: str
) -> tuple[int, int]:
    """Count the in-scope expected tuples the removed layer was the only layer to report.

    A tuple the removed layer reported is lost when no other layer still reports
    that location, and downgraded when another layer still does but at a lower
    severity. Removing layer 3 from a missing PCA term leaves layer 4's warning
    at the same location, so that fault is downgraded, not lost.
    """
    lost = downgraded = 0
    for item in incremental:
        if item.layer != removed or item not in actual:
            continue
        remaining = [
            other for other in actual
            if other.layer != removed and _location(other) == _location(item)
        ]
        if not remaining:
            lost += 1
        elif max(SEVERITY_RANK[other.severity] for other in remaining) < SEVERITY_RANK[item.severity]:
            downgraded += 1
    return lost, downgraded


def execute() -> list[dict[str, object]]:
    source = OUTPUT_ROOT / "observations.csv"
    if not source.is_file():
        raise RuntimeError("RO3 observations.csv is required before ablation")
    with source.open(encoding="utf-8", newline="") as handle:
        observations = list(csv.DictReader(handle))

    output: list[dict[str, object]] = []
    for condition in CONDITIONS:
        members = [row for row in observations if row["condition"] == condition]
        for removed in LAYERS:
            detection_loss = severity_downgrades = decision_changes = 0
            accept_reject_flips = reject_accept_flips = 0
            for row in members:
                full = _tuples(row["actual_tuples"])
                ablated = {item for item in full if item.layer != removed}
                availability = {
                    "term_existence": row["term_available"].lower() == "true",
                    "applicability": row["applicability_available"].lower() == "true",
                }
                full_status = recompute_status(full, availability)
                ablated_status = recompute_status(ablated, availability)
                lost, downgraded = ablation_effect(_tuples(row["incremental_tuples"]), full, removed)
                detection_loss += lost
                severity_downgrades += downgraded
                if full_status != ablated_status:
                    decision_changes += 1
                    full_accept = full_status in {"pass", "warning"}
                    ablated_accept = ablated_status in {"pass", "warning"}
                    accept_reject_flips += full_accept and not ablated_accept
                    reject_accept_flips += not full_accept and ablated_accept
            output.append({
                "record_type": "ablation", "condition": condition, "removed_layer": removed,
                "left_layer": "", "right_layer": "", "documents": len(members),
                "detection_loss": detection_loss, "severity_downgrades": severity_downgrades,
                "decision_changes": decision_changes, "accept_to_reject": accept_reject_flips,
                "reject_to_accept": reject_accept_flips, "operator_overlap": "",
            })

        operator_layers: dict[str, set[str]] = defaultdict(set)
        for row in members:
            if row["tier"] != "single_fault" or row["neutral"].lower() == "true":
                continue
            incremental_locations = {_location(item) for item in _tuples(row["incremental_tuples"])}
            for item in _tuples(row["actual_tuples"]):
                if _location(item) in incremental_locations:
                    operator_layers[row["operator"]].add(item.layer)
        for left_index, left in enumerate(LAYERS):
            for right in LAYERS[left_index:]:
                overlap = sum({left, right}.issubset(layers) for layers in operator_layers.values())
                output.append({
                    "record_type": "overlap", "condition": condition, "removed_layer": "",
                    "left_layer": left, "right_layer": right, "documents": len(members),
                    "detection_loss": "", "severity_downgrades": "", "decision_changes": "",
                    "accept_to_reject": "", "reject_to_accept": "", "operator_overlap": overlap,
                })

    write_csv_evidence(
        OUTPUT_ROOT / "ablation.csv",
        ("record_type", "condition", "removed_layer", "left_layer", "right_layer", "documents",
         "detection_loss", "severity_downgrades", "decision_changes", "accept_to_reject",
         "reject_to_accept", "operator_overlap"),
        output,
    )
    return output


def main() -> int:
    rows = execute()
    ablations = [row for row in rows if row["record_type"] == "ablation"]
    print(f"RO3 ablation: {len(ablations)} layer-condition results written")
    return 0 if len(ablations) == len(LAYERS) * len(CONDITIONS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
