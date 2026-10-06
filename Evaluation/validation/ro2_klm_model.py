#!/usr/bin/env python3
"""Apply the preregistered KLM model to RO2 browser traces."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

EVALUATION_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = EVALUATION_ROOT.parent
PACKAGE_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.evidence import sha256_file, write_csv_evidence, write_evidence
from validation.common.metrics import median_and_iqr
from validation.common.ro1 import load_population, registered_seed_book
from validation.common.ro2_cost import (
    apply_mental_heuristics,
    calculate_klm,
    registered_sequence,
    sequence_text,
)


INPUT = PACKAGE_ROOT / "outputs" / "ro2" / "walkthrough_runs.csv"
OUTPUT = PACKAGE_ROOT / "outputs" / "ro2" / "klm_model.csv"
SUMMARY = PACKAGE_ROOT / "outputs" / "ro2" / "cost_summary.json"
CONFIG = PACKAGE_ROOT / "config" / "ro2_cost_model.yaml"
FIELDS = [
    "case_id", "seed", "class_uri", "control", "original_operator_sequence",
    "heuristic_operator_sequence", "K_count", "P_count", "H_count", "M_count",
    "R_count", "K_seconds", "P_seconds", "H_seconds", "M_seconds", "R_seconds",
    "predicted_seconds", "uncertainty_lower_seconds", "uncertainty_upper_seconds",
    "measured_response_seconds", "comparator_status",
]


def determine_verdict(
    *, observed: int, expected: int, failures: int, missing_latency: int, modelled: int
) -> str:
    if observed != expected:
        return "pending"
    if failures or missing_latency or modelled != observed:
        return "partially_supported"
    return "supported"


def _distribution(rows: list[dict], field: str) -> dict[str, float | int] | None:
    values = [float(row[field]) for row in rows if row.get(field) not in (None, "")]
    return median_and_iqr(values) if values else None


def execute() -> tuple[dict, str]:
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    if not INPUT.is_file():
        write_evidence(
            SUMMARY,
            study_id="E-RO2",
            observations={"status": "incomplete", "reason": "walkthrough_runs.csv is missing"},
            metrics={"expected_runs": 2340, "observed_runs": 0, "comparator": config["comparator"]},
            verdict_value="pending",
            limitations=(config["comparator"]["report_text"],),
        )
        return {"observed_runs": 0}, "pending"
    with INPUT.open(encoding="utf-8", newline="") as handle:
        walkthrough = list(csv.DictReader(handle))

    model_rows = []
    missing_latency = 0
    for row in walkthrough:
        latency_text = row.get("class_mapping_latency_ms", "")
        if not latency_text:
            missing_latency += 1
            continue
        response_seconds = float(latency_text) / 1000.0
        field_lengths = [int(value) for value in json.loads(row["field_keystrokes_json"])]
        class_keystrokes = int(row.get("class_keystrokes") or (int(row["keystrokes"]) - sum(field_lengths)))
        finalize_keystrokes = int(row.get("finalize_keystrokes") or 0)
        original = registered_sequence(
            class_keystrokes=class_keystrokes,
            field_keystrokes=field_lengths,
            response_seconds=response_seconds,
            finalize_keystrokes=finalize_keystrokes,
        )
        after = apply_mental_heuristics(original)
        result = calculate_klm(
            after,
            config["operator_seconds"],
            uncertainty=float(config["uncertainty_fraction"]),
        )
        counts = result["counts"]
        contributions = result["contributions_seconds"]
        model_rows.append(
            {
                "case_id": row["case_id"],
                "seed": row["seed"],
                "class_uri": row["class_uri"],
                "control": row["control"],
                "original_operator_sequence": sequence_text(original),
                "heuristic_operator_sequence": sequence_text(after),
                **{f"{kind}_count": counts[kind] for kind in ("K", "P", "H", "M", "R")},
                **{f"{kind}_seconds": round(float(contributions[kind]), 6) for kind in ("K", "P", "H", "M", "R")},
                "predicted_seconds": round(float(result["predicted_seconds"]), 6),
                "uncertainty_lower_seconds": round(float(result["lower_seconds"]), 6),
                "uncertainty_upper_seconds": round(float(result["upper_seconds"]), 6),
                "measured_response_seconds": round(response_seconds, 6),
                "comparator_status": config["comparator"]["report_text"],
            }
        )
    write_csv_evidence(OUTPUT, FIELDS, model_rows)

    population, _ = load_population(REPO_ROOT)
    seeds = registered_seed_book(PACKAGE_ROOT).for_group("ro2")
    expected = len(population.equipment_classes) * len(seeds)
    failures = sum(row.get("pass") != "true" for row in walkthrough)
    exceeding = sum(row.get("latency_exceeds_1350_ms") == "true" for row in walkthrough)
    verdict = determine_verdict(
        observed=len(walkthrough), expected=expected, failures=failures,
        missing_latency=missing_latency, modelled=len(model_rows),
    )
    controls = {
        name: [row for row in walkthrough if name in row.get("control", "").split(";")]
        for name in ("stable_repeat", "small_decision_set", "large_decision_set")
    }
    stable_interactions = {row["interactions"] for row in controls["stable_repeat"]}
    metrics = {
        "expected_runs": expected,
        "observed_runs": len(walkthrough),
        "modelled_runs": len(model_rows),
        "failed_walkthroughs": failures,
        "missing_response_latencies": missing_latency,
        "interactions_per_row": _distribution(walkthrough, "interactions"),
        "requests_per_row": _distribution(walkthrough, "http_requests"),
        "api_requests_per_row": _distribution(walkthrough, "api_requests"),
        "response_latency_ms": _distribution(walkthrough, "class_mapping_latency_ms"),
        "response_latency_exceeding_1350_ms": exceeding,
        "response_latency_exceeding_1350_ms_proportion": exceeding / len(walkthrough) if walkthrough else None,
        "predicted_expert_seconds": _distribution(model_rows, "predicted_seconds"),
        "uncertainty_fraction": config["uncertainty_fraction"],
        "operator_seconds": config["operator_seconds"],
        "controls": {
            "stable_repeat_runs": len(controls["stable_repeat"]),
            "stable_repeat_interaction_counts": sorted(stable_interactions),
            "stable_repeat_pass": bool(controls["stable_repeat"]) and len(stable_interactions) == 1,
            "small_decision_set_runs": len(controls["small_decision_set"]),
            "large_decision_set_runs": len(controls["large_decision_set"]),
        },
        "comparator": config["comparator"],
        "complete": verdict == "supported",
    }
    observations = {
        "task_boundary": config["task_boundary"],
        "mental_operator_heuristics": config["mental_operator_heuristics"],
        "response_operator": config["response_operator"],
        "walkthrough_csv": {"path": "ro2/walkthrough_runs.csv", "sha256": sha256_file(INPUT)},
        "klm_csv": {"path": "ro2/klm_model.csv", "sha256": sha256_file(OUTPUT)},
        "comparator_decision": config["comparator"]["report_text"],
    }
    write_evidence(
        SUMMARY,
        study_id="E-RO2",
        observations=observations,
        metrics=metrics,
        verdict_value=verdict,
        seeds=seeds,
        limitations=(
            "KLM predicts expert execution time; it is not observed human completion time.",
            config["comparator"]["report_text"],
        ),
    )
    return metrics, verdict


def main() -> int:
    metrics, verdict = execute()
    print(
        f"RO2 KLM: {metrics['observed_runs']} traces, "
        f"{metrics.get('modelled_runs', 0)} models, verdict={verdict}"
    )
    return 1 if verdict == "partially_supported" else 0


if __name__ == "__main__":
    from validation.common.run_log import run_logged

    raise SystemExit(run_logged("ro2_klm_model", main))
