#!/usr/bin/env python3
"""Summarise RO1 structural conformance and HermiT reasoning evidence.

Two different facts are kept apart here. Structural conformance is checked on
every registered case by parsing the generated Turtle and comparing it with an
independently constructed graph: no reasoner runs, so the recall reported in
this file is recall over *asserted* restrictions. Entailment recall under
HermiT comes from the external-tool study and is quoted, not recomputed.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

EVALUATION_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = EVALUATION_ROOT.parent
PACKAGE_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.run_log import event, track
from validation.common.evidence import write_evidence
from validation.common.ro1 import (
    Ro1Error,
    evaluate_generated_graph,
    load_case_manifest,
    load_population,
    parse_turtle,
    registered_seed_book,
)


OUTPUT_ROOT = PACKAGE_ROOT / "outputs" / "ro1"
CASE_MANIFEST = OUTPUT_ROOT / "case_manifest.json"
GENERATED_ROOT = OUTPUT_ROOT / "artifacts" / "generated"
EXTERNAL_EVIDENCE = OUTPUT_ROOT / "external_tools.json"


def execute(limit: int | None = None) -> tuple[dict[str, Any], str]:
    population, _ = load_population(REPO_ROOT)
    population.assert_registered_counts()
    seeds = registered_seed_book(PACKAGE_ROOT).for_group("ro1")
    all_cases = load_case_manifest(CASE_MANIFEST)
    cases = all_cases[:limit] if limit is not None else all_cases
    observations = []
    for case in track(cases, "conformance and reasoning cases"):
        artifact = GENERATED_ROOT / f"{case.case_id}.ttl"
        if not artifact.is_file():
            observations.append({"case_id": case.case_id, "status": "missing", "pass": False})
            continue
        try:
            result = evaluate_generated_graph(case, parse_turtle(artifact.read_bytes()), population)
            observations.append(
                {
                    "case_id": case.case_id,
                    "status": "complete",
                    "signature_violation_count": len(result["structural_violations"]),
                    "expected_restrictions": result["expected_restriction_count"],
                    "observed_restrictions": result["actual_restriction_count"],
                    # Recall over asserted restrictions. No reasoner is involved
                    # here; entailment recall is quoted from external_tools.json.
                    "asserted_restriction_recall": min(
                        result["quality"]["recall"], result["activity"]["recall"]
                    ),
                    "pass": result["pass"],
                }
            )
        except Exception as exc:
            observations.append(
                {"case_id": case.case_id, "status": "failed", "error": str(exc), "pass": False}
            )

    external = None
    if EXTERNAL_EVIDENCE.is_file():
        external = json.loads(EXTERNAL_EVIDENCE.read_text(encoding="utf-8"))
    hermit_metrics = (external or {}).get("metrics", {})
    external_verdict = (external or {}).get("verdict", "pending")
    passed = sum(1 for item in observations if item["pass"])
    full_population = len(cases) == len(all_cases)
    structural_pass = bool(cases) and passed == len(cases)
    reasoning_complete = external_verdict in {"supported", "not_supported"}
    reasoning_pass = external_verdict == "supported"
    verdict = (
        "supported"
        if full_population and structural_pass and reasoning_complete and reasoning_pass
        else "pending"
        if not full_population or not reasoning_complete
        else "partially_supported"
        if structural_pass
        else "not_supported"
    )
    metrics = {
        "registered_cases": len(all_cases),
        "evaluated_cases": len(cases),
        "structurally_conformant_cases": passed,
        "signature_violations": sum(
            int(item.get("signature_violation_count", 0)) for item in observations
        ),
        "asserted_restriction_recall_one": sum(
            1 for item in observations if item.get("asserted_restriction_recall") == 1.0
        ),
        "external_reasoning_verdict": external_verdict,
        "hermit_entailment_recall_one": hermit_metrics.get("hermit_entailment_recall_one"),
        "hermit_consistent_baselines": hermit_metrics.get("hermit_consistent_baselines"),
        "hermit_unsatisfiable_mutations_detected": hermit_metrics.get(
            "hermit_unsatisfiable_mutations_detected"
        ),
    }
    write_evidence(
        OUTPUT_ROOT / "conformance_reasoning.json",
        study_id="E-RO1",
        observations={
            "structural_cases": observations,
            "external_evidence": str(EXTERNAL_EVIDENCE),
        },
        metrics=metrics,
        verdict_value=verdict,
        seeds=seeds,
        limitations=[
            "Asserted restriction fidelity is checked exhaustively; DL reasoning uses the registered external-tool sample.",
            "asserted_restriction_recall is computed without a reasoner and is not an entailment measure; hermit_entailment_recall_one is quoted from the external-tool study.",
            "Logical coherence does not establish domain-expert agreement on selected fillers.",
        ],
    )
    return metrics, verdict


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    metrics, verdict = execute(args.limit)
    print(
        "RO1 conformance/reasoning: "
        f"{verdict}; structural={metrics['structurally_conformant_cases']}/{metrics['evaluated_cases']}"
    )
    return 0 if verdict in {"supported", "partially_supported", "pending"} else 1


if __name__ == "__main__":
    from validation.common.run_log import run_logged

    try:
        raise SystemExit(run_logged("ro1_conformance_reasoning", main))
    except (Ro1Error, FileNotFoundError) as error:
        print(f"RO1 conformance/reasoning failed: {error}", file=sys.stderr)
        raise SystemExit(2)
