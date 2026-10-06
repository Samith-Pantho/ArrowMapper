#!/usr/bin/env python3
"""W4: independent generator via `robot template` (Implementation Plan section 7).

One JVM launch merges the five pinned reference ontologies once; one further
launch per registered seed expands that seed's TSV through ROBOT's template
engine. Every one of the 2,340 registered cases is then compared against its
seed's expansion, so this is a full-tier check that costs 11 JVM launches
total, not 2,340.
"""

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
from validation.common.rdl_oracle import DEFAULT_SOURCE_PATHS
from validation.common.ro1 import (
    Ro1Error,
    load_case_manifest,
    load_population,
    parse_turtle,
    registered_seed_book,
)
from validation.common.ro1_template_oracle import (
    compare_case_against_template,
    run_template_for_seed,
)
from validation.common.ro1_tools import (
    file_record,
    materialize_offline_inputs,
    parse_owl_or_turtle,
    robot_command,
    run_command,
)

OUTPUT_ROOT = PACKAGE_ROOT / "outputs" / "ro1"
CASE_MANIFEST = OUTPUT_ROOT / "case_manifest.json"
GENERATED_ROOT = OUTPUT_ROOT / "artifacts" / "generated"
TEMPLATE_ROOT = OUTPUT_ROOT / "artifacts" / "template_oracle"


def _merge_pinned_inputs(offline_inputs: list[Path], output_dir: Path) -> dict[str, Any]:
    """Merge the five pinned reference ontologies once, without the generated
    module, so every seed's template expansion can resolve hasQuality and
    participantIn by their registered rdfs:label against the same closure."""
    command = robot_command()
    if command is None:
        return {"status": "incomplete", "reason": "ROBOT is not configured"}
    output_dir.mkdir(parents=True, exist_ok=True)
    merged = output_dir / "pinned_merged.owl"
    args = [*command, "merge"]
    for path in offline_inputs:
        args.extend(["--input", str(path.resolve())])
    args.extend(["--output", str(merged.resolve())])
    result = run_command(args, cwd=output_dir, timeout=300.0)
    if result["timed_out"]:
        status = "incomplete"
    elif result["exit_code"] == 0:
        status = "complete"
    else:
        status = "tool_error"
    return {
        "status": status,
        "output_path": merged if status == "complete" else None,
        "output": file_record(merged) if status == "complete" else None,
        "detail": (result["stderr"] or result["stdout"])[-2000:] if status != "complete" else None,
    }


def execute(seed_limit: int | None = None) -> tuple[dict[str, Any], str]:
    population, _ = load_population(REPO_ROOT)
    population.assert_registered_counts()
    seeds = registered_seed_book(PACKAGE_ROOT).for_group("ro1")
    all_cases = load_case_manifest(CASE_MANIFEST)
    pinned_inputs = [REPO_ROOT / relative for relative in DEFAULT_SOURCE_PATHS]
    offline_inputs, offline_input_records = materialize_offline_inputs(
        pinned_inputs, TEMPLATE_ROOT / "pinned_inputs"
    )
    merge = _merge_pinned_inputs(offline_inputs, TEMPLATE_ROOT)

    cases_by_seed: dict[int, list] = {}
    for case in all_cases:
        cases_by_seed.setdefault(case.seed, []).append(case)
    seeds_to_run = seeds[:seed_limit] if seed_limit is not None else seeds

    seed_observations: list[dict[str, Any]] = []
    if merge["status"] == "complete":
        for index, seed in enumerate(seeds_to_run, 1):
            seed_cases = cases_by_seed.get(seed, [])
            seed_record: dict[str, Any] = {"seed": seed, "registered_case_count": len(seed_cases)}
            if not seed_cases:
                seed_record["status"] = "incomplete"
                seed_record["error"] = "no registered cases for this seed"
                seed_observations.append(seed_record)
                continue
            seed_dir = TEMPLATE_ROOT / f"seed-{seed:02d}"
            template_result = run_template_for_seed(
                seed=seed,
                cases=seed_cases,
                pinned_merged=merge["output_path"],
                output_dir=seed_dir,
            )
            seed_record["template"] = template_result
            if template_result["status"] != "complete":
                seed_record["status"] = "incomplete"
                seed_observations.append(seed_record)
                print(f"RO1 template oracle: seed {index}/{len(seeds_to_run)} incomplete")
                continue
            template_graph, template_errors = parse_owl_or_turtle(seed_dir / f"seed-{seed:02d}-expanded.ttl")
            if template_errors:
                seed_record["status"] = "failed"
                seed_record["errors"] = template_errors
                seed_observations.append(seed_record)
                continue
            case_results = []
            for case in track(seed_cases, f"template-oracle cases, seed {seed}", every=100):
                generated = GENERATED_ROOT / f"{case.case_id}.ttl"
                if not generated.is_file():
                    case_results.append(
                        {
                            "case_id": case.case_id,
                            "seed": case.seed,
                            "status": "incomplete",
                            "error": "generated artifact is missing",
                        }
                    )
                    continue
                try:
                    actual_graph = parse_turtle(generated.read_bytes())
                except Exception as exc:  # noqa: BLE001 - a parser rejection is evidence
                    case_results.append(
                        {
                            "case_id": case.case_id,
                            "seed": case.seed,
                            "status": "failed",
                            "error": f"{type(exc).__name__}: {exc}",
                        }
                    )
                    continue
                comparison = compare_case_against_template(case, actual_graph, template_graph)
                comparison["status"] = "complete"
                case_results.append(comparison)
            seed_record["status"] = "complete"
            seed_record["cases"] = case_results
            seed_observations.append(seed_record)
            print(f"RO1 template oracle: seed {index}/{len(seeds_to_run)}")
    else:
        seed_observations.append({"status": "incomplete", "error": "pinned merge failed", "merge": merge})

    all_case_results = [item for record in seed_observations for item in record.get("cases", [])]
    compared = sum(1 for item in all_case_results if item.get("status") == "complete")
    isomorphic = sum(1 for item in all_case_results if item.get("status") == "complete" and item.get("isomorphic") is True)
    divergences = [
        item for item in all_case_results if item.get("status") == "complete" and not item.get("isomorphic")
    ]
    case_incomplete = sum(1 for item in all_case_results if item.get("status") != "complete")

    seeds_complete = sum(1 for record in seed_observations if record.get("status") == "complete")
    seeds_incomplete = any(record.get("status") != "complete" for record in seed_observations)
    total_registered_cases = len(all_cases)
    full_run = seed_limit is None

    # An observed divergence outranks an incomplete run, exactly like the
    # other full-tier RO1 checks: a --seed-limit run must not turn a real
    # disagreement into "pending" just because it covered less ground.
    observed_failure = compared > 0 and bool(divergences)
    all_expected_cases_compared = compared == sum(
        len(cases_by_seed.get(seed, [])) for seed in seeds_to_run
    )
    completed_full = full_run and seeds_complete == len(seeds) and all_expected_cases_compared
    verdict = (
        "not_supported"
        if observed_failure
        else "supported"
        if completed_full and compared > 0 and not seeds_incomplete
        else "pending"
    )
    metrics = {
        "registered_seeds": len(seeds),
        "executed_seeds": len(seeds_to_run),
        "seeds_complete": seeds_complete,
        "registered_case_population": total_registered_cases,
        "template_oracle_cases": compared,
        "template_oracle_isomorphic": isomorphic,
        "template_oracle_divergences": len(divergences),
        "template_oracle_cases_incomplete": case_incomplete,
    }
    write_evidence(
        OUTPUT_ROOT / "template_oracle.json",
        study_id="E-RO1",
        observations={
            "pinned_merge": {key: value for key, value in merge.items() if key != "output_path"},
            "offline_inputs": offline_input_records,
            "seeds": seed_observations,
        },
        metrics=metrics,
        verdict_value=verdict,
        seeds=seeds,
        limitations=[
            "The independent generator reuses the same registered seed selection (qualities/activities per case) that expected_restrictions already encodes; what it adds is a second, independently implemented OWL-writing engine (ROBOT's template expander) applied to that same selection, not a second opinion on which fillers should have been selected.",
            "The comparison is by (property, filler) pair-set equality per class (see ro1_decisions.yaml's w4_template_oracle_normalisation), not a full-graph isomorphism after stripping declarations; this is registered as equivalent for the single-restriction-shape grammar this study evaluates.",
            "Properties inside a ROBOT template Manchester expression must be referenced by rdfs:label, not CURIE or IRI (confirmed against the pinned jar); classes may use CURIEs. This is load-bearing for how the per-seed TSV is built.",
        ],
    )
    return metrics, verdict


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed-limit", type=int, default=None)
    args = parser.parse_args()
    metrics, verdict = execute(args.seed_limit)
    print(
        f"RO1 template oracle: {verdict}; "
        f"{metrics['template_oracle_isomorphic']}/{metrics['template_oracle_cases']} isomorphic"
    )
    return 0 if verdict in {"supported", "pending"} else 1


if __name__ == "__main__":
    from validation.common.run_log import run_logged

    try:
        raise SystemExit(run_logged("ro1_template_oracle", main))
    except (Ro1Error, FileNotFoundError) as error:
        print(f"RO1 template oracle evaluation failed: {error}", file=sys.stderr)
        raise SystemExit(2)
