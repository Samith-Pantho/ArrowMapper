#!/usr/bin/env python3
"""Evaluate RO1 competency questions against downloaded production outputs."""

from __future__ import annotations

import argparse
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
    HAS_QUALITY,
    PARTICIPANT_IN,
    Ro1Error,
    evaluate_generated_graph,
    load_case_manifest,
    load_population,
    parse_turtle,
    registered_seed_book,
)


OUTPUT_ROOT = PACKAGE_ROOT / "outputs" / "ro1"
CASE_MANIFEST = OUTPUT_ROOT / "case_manifest.json"
ARTIFACT_ROOT = OUTPUT_ROOT / "artifacts" / "generated"


QUESTIONS = {
    "CQ1": "Does every selected quality become a lis:hasQuality owl:someValuesFrom restriction?",
    "CQ2": "Does every selected activity become a lis:participantIn owl:someValuesFrom restriction?",
    "CQ3": "Does the generated RDF exclude unselected fillers and unrelated predicates?",
    "CQ4": "Does every generated restriction use the registered four-triple OWL restriction shape?",
    "CQ5": "Is the generated RDF graph isomorphic to an independently constructed expected graph?",
}


def execute(limit: int | None = None) -> tuple[dict[str, Any], str]:
    population, _ = load_population(REPO_ROOT)
    population.assert_registered_counts()
    seeds = registered_seed_book(PACKAGE_ROOT).for_group("ro1")
    cases = load_case_manifest(CASE_MANIFEST)
    registered_count = len(cases)
    if limit is not None:
        cases = cases[:limit]

    observations: list[dict[str, Any]] = []
    missing_artifacts: list[str] = []
    question_passes = {identifier: 0 for identifier in QUESTIONS}
    for case in track(cases, "competency-question cases"):
        path = ARTIFACT_ROOT / f"{case.case_id}.ttl"
        if not path.is_file():
            missing_artifacts.append(case.case_id)
            continue
        result = evaluate_generated_graph(case, parse_turtle(path.read_bytes()), population)
        q_metrics = result["quality"]
        a_metrics = result["activity"]
        answers = {
            "CQ1": q_metrics["recall"] == 1.0 and q_metrics["false_negative"] == 0,
            "CQ2": a_metrics["recall"] == 1.0 and a_metrics["false_negative"] == 0,
            "CQ3": (
                q_metrics["precision"] == 1.0
                and a_metrics["precision"] == 1.0
                and not result["unexpected"]
            ),
            "CQ4": not result["structural_violations"],
            "CQ5": result["isomorphic"],
        }
        for identifier, passed in answers.items():
            question_passes[identifier] += int(passed)
        observations.append(
            {
                "case_id": case.case_id,
                "class_uri": case.class_uri,
                "answers": answers,
                "missing": result["missing"],
                "unexpected": result["unexpected"],
                "structural_violations": result["structural_violations"],
            }
        )

    executed = len(observations)
    completed_full = len(cases) == registered_count and not missing_artifacts
    metrics = {
        "registered_cases": registered_count,
        "requested_cases": len(cases),
        "evaluated_cases": executed,
        "missing_artifact_count": len(missing_artifacts),
        "questions": {
            identifier: {
                "question": question,
                "passed": question_passes[identifier],
                "total": executed,
                "rate": question_passes[identifier] / executed if executed else 0.0,
            }
            for identifier, question in QUESTIONS.items()
        },
        "quality_predicate": HAS_QUALITY,
        "activity_predicate": PARTICIPANT_IN,
    }
    all_pass = executed > 0 and all(value == executed for value in question_passes.values())
    verdict = "supported" if completed_full and all_pass else "pending" if not completed_full else "not_supported"
    write_evidence(
        OUTPUT_ROOT / "competency_questions.json",
        study_id="E-RO1",
        observations={"cases": observations, "missing_artifacts": missing_artifacts},
        metrics=metrics,
        verdict_value=verdict,
        seeds=seeds,
        limitations=["Competency questions establish encoding fidelity, not industrial suitability."],
    )
    return metrics, verdict


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    metrics, verdict = execute(args.limit)
    print(f"RO1 competency questions: {verdict}; evaluated {metrics['evaluated_cases']} cases")
    return 0 if verdict in {"supported", "pending"} else 1


if __name__ == "__main__":
    from validation.common.run_log import run_logged

    try:
        raise SystemExit(run_logged("ro1_competency_questions", main))
    except (Ro1Error, FileNotFoundError) as error:
        print(f"RO1 competency-question evaluation failed: {error}", file=sys.stderr)
        raise SystemExit(2)
