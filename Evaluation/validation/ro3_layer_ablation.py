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


def _tuples(value: str) -> set[ViolationTuple]:
    return {ViolationTuple(**item) for item in json.loads(value or "[]")}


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
                incremental = _tuples(row["incremental_tuples"])
                if incremental and incremental.issubset(full) and not incremental.issubset(ablated):
                    detection_loss += 1
                    remaining_locations = {(item.section_id, item.row_id, item.field) for item in ablated}
                    if any(
                        (item.section_id, item.row_id, item.field) in remaining_locations
                        for item in incremental
                    ):
                        severity_downgrades += 1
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
            for item in _tuples(row["actual_tuples"]):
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
