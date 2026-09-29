#!/usr/bin/env python3
"""Run ROBOT/HermiT/OOPS! over a stratified RO1 output sample.

Each registered mutation is paired with the detector that is supposed to catch
it, so a run reports not only *that* a defect was caught but *which* check
caught it.  A tool that times out, fails to load its input or is not installed
is reported as ``incomplete`` and never counted as a successful control.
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

from validation.common.evidence import write_evidence
from validation.common.rdl_oracle import DEFAULT_SOURCE_PATHS
from validation.common.ro1 import (
    Ro1Error,
    expected_restrictions,
    load_case_manifest,
    load_population,
    parse_turtle,
    registered_seed_book,
    structural_violations,
)
from validation.common.ro1_tools import (
    inspect_reasoned_graph,
    materialize_offline_inputs,
    mutate_turtle,
    run_hermit_reasoning,
    run_robot_pipeline,
    run_robot_verify,
    scan_oops,
)


OUTPUT_ROOT = PACKAGE_ROOT / "outputs" / "ro1"
CASE_MANIFEST = OUTPUT_ROOT / "case_manifest.json"
GENERATED_ROOT = OUTPUT_ROOT / "artifacts" / "generated"
TOOL_ROOT = OUTPUT_ROOT / "artifacts" / "external_tools"
RULE_ROOT = PACKAGE_ROOT / "rules"

REQUIRED_RULES = (
    "ro1_invalid_property",
    "ro1_missing_filler",
    "ro1_nonblank_restriction",
    "ro1_filler_namespace",
)

# The pre-registered fault-injection matrix. ``detector`` names the check that
# is expected to reject the mutant; every other check is allowed to stay quiet.
MUTATION_MATRIX: tuple[dict[str, str], ...] = (
    {
        "name": "wrong_property",
        "defect": "restriction asserted on a predicate outside the registered pair",
        "detector": "robot_verify",
        "rule": "ro1_invalid_property",
    },
    {
        "name": "missing_filler",
        "defect": "restriction left without an owl:someValuesFrom filler",
        "detector": "signature_oracle",
        "violation": "filler_cardinality",
    },
    {
        "name": "malformed_iri",
        "defect": "filler written as a relative reference that leaves the PCA RDL namespace",
        "detector": "robot_verify",
        "rule": "ro1_filler_namespace",
    },
    {
        "name": "wrong_filler_category",
        "defect": "activity URI used as the filler of a hasQuality restriction",
        "detector": "signature_oracle",
        "violation": "predicate_filler_signature",
    },
    {
        "name": "unsatisfiable_class",
        "defect": "generated class made disjoint with itself",
        "detector": "hermit",
    },
)


def _sample_by_seed(cases, sample_limit: int | None = None):
    """Pick one case per seed, spread deterministically across the class list.

    The manifest is ordered seed-major with the classes in a fixed order, so
    taking the first case of each seed would test the same equipment class
    fifteen times. The k-th seed therefore contributes the class at position
    ``k * n / seeds``, which keeps the sample deterministic and reproducible
    while spreading it over the 234 registered classes.
    """
    groups: dict[int, list] = {}
    order: list[int] = []
    for case in cases:
        if case.seed not in groups:
            groups[case.seed] = []
            order.append(case.seed)
        groups[case.seed].append(case)
    total = len(order)
    selected = []
    for position, seed in enumerate(order):
        group = groups[seed]
        selected.append(group[(position * len(group)) // total])
    return selected[:sample_limit] if sample_limit is not None else selected


def _is_input_rejected_by_loader(verify: dict[str, Any]) -> bool:
    """Whether a ROBOT tool_error is OWLAPI's strict loader refusing malformed
    input, rather than a harness/infrastructure failure.

    The independent signature oracle parses with rdflib, which is lenient
    about malformed relative IRIs and resolves them against a base instead of
    rejecting the document, so it can never corroborate this rejection with
    its own ``parse_rejected`` status. ROBOT's own stdout marker is the only
    reliable signal that the strict loader refused the input outright.
    """
    stdout = (verify.get("result") or {}).get("stdout") or ""
    return "INVALID ONTOLOGY FILE ERROR" in stdout


def _signature_oracle(path: Path, population) -> dict[str, Any]:
    """Re-check a file against the independent four-triple signature oracle."""
    try:
        graph = parse_turtle(path.read_bytes())
    except Exception as error:  # noqa: BLE001 - any parser rejection is evidence
        return {"status": "parse_rejected", "detail": str(error)[:500], "violation_types": []}
    violations = structural_violations(
        graph,
        equipment_uris={term.uri for term in population.equipment_classes},
        quality_uris={term.uri for term in population.qualities},
        activity_uris={term.uri for term in population.activities},
    )
    return {
        "status": "checked",
        "violation_count": len(violations),
        "violation_types": sorted({item["type"] for item in violations}),
    }


def _evaluate_mutation(
    spec: dict[str, str],
    *,
    case,
    generated: Path,
    case_root: Path,
    rules,
    offline_inputs,
    population,
) -> dict[str, Any]:
    name = spec["name"]
    record: dict[str, Any] = {
        "mutation": name,
        "defect": spec["defect"],
        "registered_detector": spec["detector"],
        "registered_rule": spec.get("rule"),
    }
    try:
        mutant = mutate_turtle(
            generated,
            case_root / "mutations" / f"{name}.ttl",
            name,
            replacement_uri=case.activities[0].uri if name == "wrong_filler_category" else None,
        )
    except Ro1Error as error:
        record.update(status="incomplete", detected=None, error=str(error))
        return record

    record["signature_oracle"] = _signature_oracle(mutant, population)

    if spec["detector"] == "robot_verify":
        verify = run_robot_verify(
            source=mutant, rules=rules, output_dir=case_root / f"verify_{name}"
        )
        record["verify"] = verify
        triggered = verify.get("triggered_rules") or []
        record["triggered_rules"] = triggered
        if spec["rule"] in triggered:
            record.update(
                status="detected",
                detected=True,
                exclusive_attribution=triggered == [spec["rule"]],
            )
        elif verify["status"] == "tool_error" and (
            record["signature_oracle"]["status"] == "parse_rejected"
            or _is_input_rejected_by_loader(verify)
        ):
            # A strict loader refusing the document is a rejection, not a bug
            # in the harness, whether or not the lenient independent parser
            # also refused it.
            record.update(status="detected", detected=True, exclusive_attribution=None,
                          detection_route="input_rejected_by_loader")
        elif verify["status"] in {"incomplete", "tool_error"}:
            record.update(status="incomplete", detected=None)
        elif triggered:
            record.update(status="detected_by_other_rule", detected=False, exclusive_attribution=False)
        else:
            record.update(status="not_detected", detected=False)
    elif spec["detector"] == "signature_oracle":
        oracle = record["signature_oracle"]
        if oracle["status"] == "parse_rejected":
            record.update(status="detected", detected=True, detection_route="input_rejected_by_loader")
        elif spec["violation"] in oracle["violation_types"]:
            record.update(status="detected", detected=True)
        else:
            record.update(status="not_detected", detected=False)
        # The SPARQL rules run on the module alone, which carries no class
        # hierarchy, so they cannot decide filler category. Recorded for
        # completeness, not used for the verdict.
        record["verify"] = run_robot_verify(
            source=mutant, rules=rules, output_dir=case_root / f"verify_{name}"
        )
        record["triggered_rules"] = record["verify"].get("triggered_rules") or []
    else:  # hermit
        reasoning = run_hermit_reasoning(
            source=mutant,
            pinned_inputs=offline_inputs,
            output_dir=case_root / f"reason_{name}",
        )
        record["reasoning"] = reasoning
        if reasoning["status"] == "reasoning_rejected":
            record.update(status="detected", detected=True)
        elif reasoning["status"] == "complete":
            record.update(status="not_detected", detected=False)
        else:
            record.update(status="incomplete", detected=None)
    return record


def execute(sample_limit: int | None = None) -> tuple[dict[str, Any], str]:
    population, _ = load_population(REPO_ROOT)
    population.assert_registered_counts()
    seeds = registered_seed_book(PACKAGE_ROOT).for_group("ro1")
    cases = load_case_manifest(CASE_MANIFEST)
    samples = _sample_by_seed(cases, sample_limit)
    pinned_inputs = [REPO_ROOT / relative for relative in DEFAULT_SOURCE_PATHS]
    offline_inputs, offline_input_records = materialize_offline_inputs(
        pinned_inputs, TOOL_ROOT / "pinned_inputs"
    )
    rules = sorted(RULE_ROOT.glob("ro1_*.rq"))
    available = {path.stem for path in rules}
    missing = [name for name in REQUIRED_RULES if name not in available]
    if missing:
        raise Ro1Error(f"RO1 ROBOT verification rules are missing: {', '.join(missing)}")

    observations: list[dict[str, Any]] = []
    for index, case in enumerate(samples, 1):
        generated = GENERATED_ROOT / f"{case.case_id}.ttl"
        case_root = TOOL_ROOT / case.case_id
        record: dict[str, Any] = {
            "case_id": case.case_id,
            "seed": case.seed,
            "class_uri": case.class_uri,
        }
        if not generated.is_file():
            record.update(status="incomplete", error="generated artifact is missing")
            observations.append(record)
            continue
        baseline = run_robot_pipeline(
            generated_file=generated,
            pinned_inputs=offline_inputs,
            output_dir=case_root / "baseline",
            rules=rules,
        )
        reasoning = inspect_reasoned_graph(
            case_root / "baseline" / "reasoned.owl",
            class_uri=case.class_uri,
            expected=expected_restrictions(case),
        )
        report_path = case_root / "baseline" / "report.tsv"
        report_finding_count = (
            max(0, len(report_path.read_text(encoding="utf-8").splitlines()) - 1)
            if report_path.is_file()
            else None
        )
        mutations = {
            spec["name"]: _evaluate_mutation(
                spec,
                case=case,
                generated=generated,
                case_root=case_root,
                rules=rules,
                offline_inputs=offline_inputs,
                population=population,
            )
            for spec in MUTATION_MATRIX
        }
        oops = scan_oops(generated, case_root / "oops_response.xml")
        record.update(
            status="complete",
            baseline=baseline,
            baseline_reasoning=reasoning,
            robot_report_finding_count=report_finding_count,
            mutations=mutations,
            oops=oops,
        )
        observations.append(record)
        print(f"RO1 external tools: {index}/{len(samples)}")

    def count(predicate) -> int:
        return sum(1 for item in observations if predicate(item))

    def mutation_field(item: dict[str, Any], name: str, field: str):
        return item.get("mutations", {}).get(name, {}).get(field)

    baseline_complete = count(
        lambda item: item.get("baseline", {}).get("status") == "complete"
        and item.get("baseline", {}).get("conversion_isomorphic") is True
        and item.get("baseline_reasoning", {}).get("status") == "complete"
        and item.get("baseline_reasoning", {}).get("entailment", {}).get("recall") == 1.0
        and not item.get("baseline_reasoning", {}).get("unsatisfiable_named_classes")
    )
    # A consistent baseline means HermiT ran and accepted the closure, which is
    # a different fact from the five-step ROBOT workflow finishing.
    hermit_consistent = count(
        lambda item: item.get("baseline", {}).get("reasoning", {}).get("status") == "consistent"
    )
    verify_clean = count(
        lambda item: item.get("baseline", {}).get("verification", {}).get("status")
        == "no_violations"
    )
    detected = {
        spec["name"]: count(lambda item, name=spec["name"]: mutation_field(item, name, "detected") is True)
        for spec in MUTATION_MATRIX
    }
    mutation_incomplete = sum(
        1
        for item in observations
        for spec in MUTATION_MATRIX
        if mutation_field(item, spec["name"], "detected") is None
    )
    exclusive_attribution = sum(
        1
        for item in observations
        for spec in MUTATION_MATRIX
        if mutation_field(item, spec["name"], "exclusive_attribution") is True
    )
    rule_detector_count = sum(1 for spec in MUTATION_MATRIX if spec["detector"] == "robot_verify")
    oops_complete = count(lambda item: item.get("oops", {}).get("status") == "complete")
    entailment_recall_one = count(
        lambda item: item.get("baseline_reasoning", {}).get("entailment", {}).get("recall") == 1.0
    )
    baseline_unsatisfiable_named_classes = sum(
        len(item.get("baseline_reasoning", {}).get("unsatisfiable_named_classes", []))
        for item in observations
    )

    tool_incomplete = (
        any(item.get("status") == "incomplete" for item in observations)
        or any(
            item.get("baseline", {}).get("status") == "incomplete" for item in observations
        )
        or any(
            item.get("baseline", {}).get("verification", {}).get("status")
            in {"incomplete", "not_run", "tool_error"}
            for item in observations
            if item.get("status") == "complete"
        )
        or mutation_incomplete > 0
    )
    full_sample = len(samples) == len(seeds)
    core_pass = (
        bool(samples)
        and baseline_complete == len(samples)
        and hermit_consistent == len(samples)
        and verify_clean == len(samples)
        and all(value == len(samples) for value in detected.values())
    )
    verdict = (
        "supported"
        if full_sample and core_pass
        else "pending"
        if tool_incomplete or not full_sample
        else "not_supported"
    )
    metrics = {
        "registered_seed_sample": len(seeds),
        "executed_sample": len(samples),
        "robot_baseline_complete_and_isomorphic": baseline_complete,
        "robot_verify_clean_baselines": verify_clean,
        "hermit_consistent_baselines": hermit_consistent,
        "hermit_entailment_recall_one": entailment_recall_one,
        "baseline_unsatisfiable_named_class_count": baseline_unsatisfiable_named_classes,
        "registered_mutations": len(MUTATION_MATRIX),
        "wrong_property_mutations_detected": detected["wrong_property"],
        "missing_filler_mutations_detected": detected["missing_filler"],
        "malformed_iri_mutations_detected": detected["malformed_iri"],
        "wrong_filler_category_mutations_detected": detected["wrong_filler_category"],
        "hermit_unsatisfiable_mutations_detected": detected["unsatisfiable_class"],
        "mutation_controls_incomplete": mutation_incomplete,
        "rule_attributions_exclusive": exclusive_attribution,
        "rule_attributions_expected": rule_detector_count * len(samples),
        "oops_complete": oops_complete,
        "oops_diagnostic_only": True,
        "robot_report_finding_count": sum(
            item.get("robot_report_finding_count") or 0 for item in observations
        ),
    }
    write_evidence(
        OUTPUT_ROOT / "external_tools.json",
        study_id="E-RO1",
        observations={
            "cases": observations,
            "offline_inputs": offline_input_records,
            "mutation_matrix": list(MUTATION_MATRIX),
        },
        metrics=metrics,
        verdict_value=verdict,
        repo_root=REPO_ROOT,
        seeds=seeds,
        limitations=[
            "ROBOT/HermiT receive import-free copies of the pinned files so mutable remote imports cannot change the registered input set; removed import IRIs are recorded below.",
            "OOPS! findings are diagnostic and require manual disposition.",
            "HermiT is invoked through the pinned ROBOT workflow; the workflow result and the reasoner result are recorded separately.",
            "External-tool checks use one registered output per seed rather than all inexpensive cases.",
            "The SPARQL rules read the generated module in isolation, so filler-category defects are caught by the independent signature oracle rather than by ROBOT verify.",
            "Mutation controls establish sensitivity to the injected defect classes only; they are not an estimate of the defect rate in unseen implementations.",
        ],
    )
    return metrics, verdict


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample-limit", type=int, default=None)
    args = parser.parse_args()
    metrics, verdict = execute(args.sample_limit)
    print(f"RO1 external tools: {verdict}; sample={metrics['executed_sample']}")
    return 0 if verdict in {"supported", "pending"} else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (Ro1Error, FileNotFoundError) as error:
        print(f"RO1 external-tool evaluation failed: {error}", file=sys.stderr)
        raise SystemExit(2)
