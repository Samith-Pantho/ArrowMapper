#!/usr/bin/env python3
"""Run ROBOT/HermiT/OOPS! over a stratified RO1 output sample.

Each registered mutation is paired with the detector that is supposed to catch
it, so a run reports not only *that* a defect was caught but *which* check
caught it.  A tool that times out, fails to load its input or is not installed
is reported as ``incomplete`` and never counted as a successful control.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path
from typing import Any

EVALUATION_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = EVALUATION_ROOT.parent
PACKAGE_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common import sharding
from validation.common.evidence import sha256_file, write_evidence
from validation.common.rdl_oracle import DEFAULT_SOURCE_PATHS
from validation.common.ro1 import (
    HAS_QUALITY,
    PARTICIPANT_IN,
    Ro1Error,
    expected_restrictions,
    load_case_manifest,
    load_population,
    parse_turtle,
    registered_seed_book,
    structural_violations,
)
from validation.common.ro1_tools import (
    filter_to_el_profile,
    inspect_reasoned_graph,
    is_equivalent_class_guard_violation,
    load_json_config,
    materialize_offline_inputs,
    mutate_turtle,
    normalized_conversion_graphs,
    parse_robot_report_tsv,
    run_elk_reasoning,
    run_hermit_reason_only,
    run_hermit_reasoning,
    run_robot_diff,
    run_robot_pipeline,
    run_robot_reduce,
    run_robot_report,
    run_robot_verify,
    scan_oops,
)


OUTPUT_ROOT = PACKAGE_ROOT / "outputs" / "ro1"
CASE_MANIFEST = OUTPUT_ROOT / "case_manifest.json"
GENERATED_ROOT = OUTPUT_ROOT / "artifacts" / "generated"
TOOL_ROOT = OUTPUT_ROOT / "artifacts" / "external_tools"
RULE_ROOT = PACKAGE_ROOT / "rules"
CONFIG_ROOT = PACKAGE_ROOT / "config"
MUTATION_OPERATORS_CONFIG = CONFIG_ROOT / "mutation_operators.yaml"
REPORT_CLASSIFICATION_CONFIG = CONFIG_ROOT / "robot_report_classification.yaml"
REPORT_CUSTOM_PROFILE = CONFIG_ROOT / "robot_report_profile.txt"
OOPS_DISPOSITIONS_CONFIG = CONFIG_ROOT / "ro1_oops_dispositions.yaml"

REQUIRED_RULES = (
    "ro1_invalid_property",
    "ro1_missing_filler",
    "ro1_nonblank_restriction",
    "ro1_filler_namespace",
)

# W7 disposition (see ro1_decisions.yaml's w7_reduce_redundancy_disposition):
# a reduce-removed axiom is diagnostic, not a defect, only when it is exactly
# one of the module's own two fixed-grammar restriction triples (hasQuality or
# participantIn) asserted on the case's own class -- the shape that is
# structurally redundant whenever that class's registered PCA RDL ancestry
# already carries the identical restriction. Any other axiom shape or subject
# stays in scope.
_REDUCE_TEMPLATE_RESTRICTION_AXIOM = re.compile(
    r"^SubClassOf\(<([^>]+)> ObjectSomeValuesFrom\(<([^>]+)> <[^>]+>\)\)$"
)


def _is_template_inherited_redundancy(axiom_line: str, *, class_uri: str) -> bool:
    match = _REDUCE_TEMPLATE_RESTRICTION_AXIOM.match(axiom_line.strip())
    if not match:
        return False
    subject, prop = match.groups()
    return subject == class_uri and prop in (HAS_QUALITY, PARTICIPANT_IN)


def load_mutation_matrix() -> tuple[dict[str, Any], ...]:
    """Read the registered fault-injection matrix from ``mutation_operators.yaml``.

    W3: the matrix is a data file, not a Python literal, so adding an operator
    is a config change. ``detector`` names the check expected to reject the
    mutant; every other check is allowed to stay quiet. ``rule_or_violation``
    is remapped to the ``rule``/``violation`` key each detector branch in
    ``_evaluate_mutation`` already expects.
    """
    config = load_json_config(MUTATION_OPERATORS_CONFIG)
    matrix = []
    for operator in config["operators"]:
        spec = {
            "name": operator["id"],
            "defect": operator["defect"],
            "detector": operator["detector"],
        }
        key = {"robot_verify": "rule", "signature_oracle": "violation"}.get(operator["detector"])
        if key is not None:
            spec[key] = operator["rule_or_violation"]
        matrix.append(spec)
    return tuple(matrix)


MUTATION_MATRIX: tuple[dict[str, str], ...] = load_mutation_matrix()


def load_report_classification() -> dict[str, dict[str, Any]]:
    """W1: the registered {check_name: {default_level, category, rationale}} table."""
    config = load_json_config(REPORT_CLASSIFICATION_CONFIG)
    return {entry["check"]: entry for entry in config["checks"]}


def classify_report_findings(
    counts: dict[str, int], classification: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    """W1: turn a raw per-check finding count into a registered classification.

    Principle 3 (unknown input fails the study): a check name absent from the
    registered table is reported as unclassified rather than silently ignored
    or silently counted as in-scope.
    """
    by_category: dict[str, int] = {}
    unclassified: list[str] = []
    in_scope_findings = 0
    for check_name, count in counts.items():
        entry = classification.get(check_name)
        if entry is None:
            unclassified.append(check_name)
            continue
        category = entry["category"]
        by_category[category] = by_category.get(category, 0) + count
        if category == "in_scope":
            in_scope_findings += count
    return {
        "total_findings": sum(counts.values()),
        "findings_by_category": by_category,
        "in_scope_findings": in_scope_findings,
        "unclassified_checks": sorted(unclassified),
    }


def load_oops_dispositions() -> dict[str, dict[str, Any]]:
    """W2: the registered {pitfall_code: {disposition, justification, citation}} table."""
    config = load_json_config(OOPS_DISPOSITIONS_CONFIG)
    return {entry["code"]: entry for entry in config["oops_pitfall_dispositions"]}


def classify_oops_pitfalls(
    codes: list[str], dispositions: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    """W2: attach the registered disposition to each pitfall OOPS! reported.

    Principle 3: an observed pitfall with no registered disposition, or one
    registered ``in_scope`` (a defect class this study tests for) or
    ``absent_by_construction`` (a positively wrong construct the registered
    grammar never emits under any code path -- its presence would mean the
    generator emitted something entirely outside its registered shape), is a
    candidate RO1 defect and must not be waved through as diagnostic noise.
    ``diagnostic_packaging`` and ``diagnostic_isolated_scan_artifact`` are the
    only dispositions that do not fail the study.
    """
    dispositioned = []
    unregistered: list[str] = []
    in_scope: list[str] = []
    absent_by_construction: list[str] = []
    for code in codes:
        entry = dispositions.get(code)
        if entry is None:
            unregistered.append(code)
            continue
        dispositioned.append(entry)
        if entry["disposition"] == "in_scope":
            in_scope.append(code)
        elif entry["disposition"] == "absent_by_construction":
            absent_by_construction.append(code)
    return {
        "pitfalls": dispositioned,
        "unregistered_pitfalls": sorted(set(unregistered)),
        "in_scope_pitfalls": sorted(set(in_scope)),
        "absent_by_construction_pitfalls": sorted(set(absent_by_construction)),
    }


def write_mutation_coverage_csv(path: Path) -> dict[str, Any]:
    """W3: two-way operator<->pitfall coverage tables, from the registered config.

    Returns the summary counters ``ro1_external_tool_checks.execute`` needs;
    the CSV itself is the artefact §7 point 4 of the implementation plan asks
    for.
    """
    config = load_json_config(MUTATION_OPERATORS_CONFIG)
    operators = config["operators"]
    pitfalls = config["catalogue_coverage"]["pitfalls"]
    pitfall_names = load_oops_dispositions()

    operators_without_counterpart = [op["id"] for op in operators if op.get("catalogue_pitfall") is None]
    status_counts: dict[str, int] = {}
    for pitfall in pitfalls:
        status_counts[pitfall["status"]] = status_counts.get(pitfall["status"], 0) + 1

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["table", "key", "value", "detail"])
        writer.writerow(["operators_to_pitfalls", "", "", ""])
        for operator in operators:
            pitfall_code = operator.get("catalogue_pitfall")
            if pitfall_code is None:
                writer.writerow(
                    ["operators_to_pitfalls", operator["id"], "no catalogue counterpart",
                     operator.get("catalogue_note", "")]
                )
            else:
                name = pitfall_names.get(pitfall_code, {}).get("name", "")
                writer.writerow(
                    ["operators_to_pitfalls", operator["id"], pitfall_code, name]
                )
        writer.writerow(["pitfalls_to_operators", "", "", ""])
        operators_by_pitfall: dict[str, list[str]] = {}
        for operator in operators:
            code = operator.get("catalogue_pitfall")
            if code is not None:
                operators_by_pitfall.setdefault(code, []).append(operator["id"])
        for pitfall in sorted(pitfalls, key=lambda item: item["code"]):
            code = pitfall["code"]
            name = pitfall_names.get(code, {}).get("name", "")
            mapped = ", ".join(operators_by_pitfall.get(code, [])) or "(none)"
            writer.writerow(["pitfalls_to_operators", code, pitfall["status"], f"{name} -> {mapped}"])

    # The table is evidence too, so it carries its own SHA-256 like every other output.
    checksum = path.with_suffix(path.suffix + ".sha256")
    checksum.write_text(f"{sha256_file(path)}  {path.name}\n", encoding="utf-8")

    return {
        "catalogue_pitfalls_total": len(pitfalls),
        "catalogue_pitfalls_injectable": status_counts.get("injectable", 0),
        "catalogue_pitfalls_observable_only": status_counts.get("observable_only", 0),
        "catalogue_pitfalls_not_expressible": status_counts.get("not_expressible", 0),
        "operators_without_catalogue_counterpart": len(operators_without_counterpart),
    }


# Registered in ro1_decisions.yaml's sample_tier_runtime_and_size decision:
# n=30 (two cases per registered seed), raised from the plan's default of one
# per seed after measuring real per-case runtime on the pinned jar.
SAMPLE_CASES_PER_SEED = 2
STUDY = "ro1_external_tool_checks"


def _sample_by_seed(cases, sample_limit: int | None = None, *, per_seed: int = SAMPLE_CASES_PER_SEED):
    """Pick ``per_seed`` cases per seed, spread deterministically across the
    class list.

    The manifest is ordered seed-major with the classes in a fixed order, so
    taking the first ``per_seed`` cases of each seed would test the same
    handful of equipment classes in every seed. Instead, the registered seeds
    and their per-seed picks are flattened into one combined index (seed-major,
    pick-minor) and spread evenly over the 234-class group with
    ``combined * n // (seeds * per_seed)``, which keeps the sample
    deterministic and reproducible while covering distinct classes both across
    seeds and within a seed's own two picks.
    """
    groups: dict[int, list] = {}
    order: list[int] = []
    for case in cases:
        if case.seed not in groups:
            groups[case.seed] = []
            order.append(case.seed)
        groups[case.seed].append(case)
    total_positions = len(order) * per_seed
    selected = []
    for seed_index, seed in enumerate(order):
        group = groups[seed]
        for pick_index in range(per_seed):
            combined = seed_index * per_seed + pick_index
            selected.append(group[(combined * len(group)) // total_positions])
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


def _evaluate_w5_w6_w7(
    *, generated: Path, case_root: Path, baseline: dict[str, Any], class_uri: str
) -> dict[str, Any]:
    """W5 (ELK/HermiT differential), W6 (`robot diff` as a second comparison
    oracle) and W7 (`reduce` and the inferred-equivalence guard) for one
    sampled baseline. Reuses the merge/reason/convert already produced by
    ``run_robot_pipeline`` rather than repeating any of those steps."""
    baseline_dir = case_root / "baseline"
    merged = baseline_dir / "merged.owl"
    converted = baseline_dir / "generated.rdf"
    result: dict[str, Any] = {}

    # W6: robot diff cross-checks the one pair rdflib already compares on the
    # sample tier (the conversion round trip). The plan's second pair ("pre-
    # versus post-replacement graphs") has no sample-tier rdflib counterpart in
    # this codebase -- the closest analogue, the sentinel digest check in
    # ro1_all_class_roundtrip.py, runs at the full 2,340-case tier, where an
    # added JVM launch per case would violate the plan's own tiering
    # discipline. That discrepancy is registered in ro1_decisions.yaml
    # rather than silently adding a mismatched or overly expensive pair.
    conversion_diff: dict[str, Any] = {"status": "not_run"}
    if converted.is_file():
        try:
            original_graph, converted_graph = normalized_conversion_graphs(generated, converted)
            normalized_dir = case_root / "diff_normalized"
            normalized_dir.mkdir(parents=True, exist_ok=True)
            left = normalized_dir / "original_normalized.ttl"
            right = normalized_dir / "converted_normalized.ttl"
            original_graph.serialize(destination=left, format="turtle")
            converted_graph.serialize(destination=right, format="turtle")
            conversion_diff = run_robot_diff(
                left=left, right=right, output_path=case_root / "diff_conversion.txt"
            )
        except Exception as exc:
            conversion_diff = {
                "status": "tool_error",
                "identical": None,
                "detail": f"{type(exc).__name__}: {exc}",
            }
    conversion_isomorphic = baseline.get("conversion_isomorphic")
    conversion_diff_ran = conversion_diff.get("status") in {"identical", "different"}
    result["conversion_diff"] = conversion_diff
    result["conversion_diff_agrees_with_rdflib"] = (
        (conversion_diff.get("identical") is conversion_isomorphic)
        if conversion_diff_ran and conversion_isomorphic is not None
        else None
    )

    # W7: reduce never reports what it removed, so a second robot diff between
    # the pre- and post-reduce files is how the redundant-axiom count is read.
    reduce_result: dict[str, Any] = {"status": "not_run"}
    reduce_diff: dict[str, Any] = {"status": "not_run"}
    redundant_axioms = None
    redundant_axioms_template_inherited = None
    redundant_axioms_other = None
    if merged.is_file():
        reduce_result = run_robot_reduce(source=merged, output_path=baseline_dir / "reduced.owl")
        if reduce_result["status"] == "complete":
            reduce_diff = run_robot_diff(
                left=merged,
                right=baseline_dir / "reduced.owl",
                output_path=case_root / "diff_reduce.txt",
            )
            if reduce_diff["status"] == "identical":
                redundant_axioms = 0
                redundant_axioms_template_inherited = 0
                redundant_axioms_other = 0
            elif reduce_diff["status"] == "different":
                redundant_axioms = reduce_diff["left_only_axioms"]
                axiom_lines = reduce_diff.get("left_only_axiom_lines") or []
                if len(axiom_lines) == redundant_axioms:
                    redundant_axioms_template_inherited = sum(
                        1
                        for line in axiom_lines
                        if _is_template_inherited_redundancy(line, class_uri=class_uri)
                    )
                else:
                    # Parsed axiom lines don't account for the whole reported
                    # count (an unexpected diff format) -- fail safe by
                    # treating everything as in-scope rather than risk
                    # silently waving through a real defect.
                    redundant_axioms_template_inherited = 0
                redundant_axioms_other = redundant_axioms - redundant_axioms_template_inherited
    result["reduce"] = reduce_result
    result["reduce_diff"] = reduce_diff
    result["redundant_axioms"] = redundant_axioms
    result["redundant_axioms_template_inherited"] = redundant_axioms_template_inherited
    result["redundant_axioms_other"] = redundant_axioms_other

    # W7: distinguish an equivalence-guard rejection from any other reasoning
    # rejection using ROBOT's own, empirically-confirmed error text.
    reasoning_detail = baseline.get("reasoning", {}).get("detail")
    result["inferred_equivalence_violation"] = is_equivalent_class_guard_violation(reasoning_detail)

    # W5: ELK/HermiT differential. The merged closure is pre-filtered to the
    # OWL 2 EL fragment both profiles are complete for (see
    # filter_to_el_profile's docstring for why a raw diff over the unfiltered
    # closure would produce false disagreements), then ELK and a second,
    # comparison-only HermiT run reason over the identical filtered input, and
    # a single literal robot diff decides agreement -- a real, unrestricted
    # axiom diff rather than a restriction-shape extraction.
    el_filter: dict[str, Any] = {"status": "not_run"}
    elk_result: dict[str, Any] = {"status": "not_run"}
    hermit_comparison_result: dict[str, Any] = {"status": "not_run"}
    reasoner_diff: dict[str, Any] = {"status": "not_run"}
    reasoner_agreement = None
    if merged.is_file():
        el_filtered = baseline_dir / "merged_el.owl"
        el_filter = filter_to_el_profile(merged, el_filtered)
        if el_filter["status"] == "complete":
            elk_result = run_elk_reasoning(merged=el_filtered, output_dir=baseline_dir)
            hermit_comparison_result = run_hermit_reason_only(
                source=el_filtered, output_path=baseline_dir / "reasoned_hermit_el.owl"
            )
            if elk_result["status"] == "complete" and hermit_comparison_result["status"] == "complete":
                reasoner_diff = run_robot_diff(
                    left=baseline_dir / "reasoned_elk.owl",
                    right=baseline_dir / "reasoned_hermit_el.owl",
                    output_path=case_root / "diff_reasoners.txt",
                )
                if reasoner_diff["status"] in {"identical", "different"}:
                    reasoner_agreement = reasoner_diff["status"] == "identical"
    result["el_filter"] = el_filter
    result["elk"] = elk_result
    result["hermit_comparison"] = hermit_comparison_result
    result["reasoner_diff"] = reasoner_diff
    result["reasoner_agreement"] = reasoner_agreement
    # elk_axioms_skipped: retained under its registered name, but now counts
    # the owl:allValuesFrom restrictions filter_to_el_profile removed before
    # ELK ever saw the ontology, rather than axioms ELK silently carried
    # through (see ro1_decisions.yaml's elk_profile_mismatch decision).
    result["elk_axioms_skipped"] = el_filter.get("axioms_removed")

    return result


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
            case=case,
            population=population,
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
        # No robot_verify call here: the four SPARQL rules run on the module
        # alone, which carries no class hierarchy, so they cannot decide any
        # of this detector's violation types and a run would only add JVM
        # overhead without informing the verdict. With the full 30-operator
        # enumeration (28 of which use this detector), running verify "for
        # completeness" on every one would multiply the sample-tier's JVM
        # launches several times over for data that was never read; see
        # ro1_decisions.yaml's sample_tier_runtime_and_size decision, which
        # is registered against the runtime this omission produces.
        oracle = record["signature_oracle"]
        if oracle["status"] == "parse_rejected":
            record.update(status="detected", detected=True, detection_route="input_rejected_by_loader")
        elif spec["violation"] in oracle["violation_types"]:
            record.update(status="detected", detected=True)
        else:
            record.update(status="not_detected", detected=False)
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


def execute(
    sample_limit: int | None = None, *, sample_positions: str | None = None, shard_out: str | None = None,
    merge_from: str | None = None, prepare: bool = False,
) -> tuple[dict[str, Any], str] | None:
    population, _ = load_population(REPO_ROOT)
    population.assert_registered_counts()
    seeds = registered_seed_book(PACKAGE_ROOT).for_group("ro1")
    cases = load_case_manifest(CASE_MANIFEST)
    all_samples = _sample_by_seed(cases, sample_limit)
    # Positions in the sampled list: a divided run gives each worker some of them. Without the option every
    # sampled case is run, exactly as before.
    if sample_positions is None:
        selected = list(enumerate(all_samples))
    else:
        wanted = sorted({int(part) for part in sample_positions.split(",") if part.strip() != ""})
        bad = [position for position in wanted if not 0 <= position < len(all_samples)]
        if bad:
            raise ValueError(f"--sample-positions {bad} outside 0..{len(all_samples) - 1}")
        selected = [(position, all_samples[position]) for position in wanted]
    samples = [case for _, case in selected]
    pinned_inputs = [REPO_ROOT / relative for relative in DEFAULT_SOURCE_PATHS]
    prepared_directory = TOOL_ROOT / "pinned_inputs"
    if shard_out and not prepare or merge_from:
        # The copies are shared by every worker, so one step makes them (--prepare) and the rest only read them.
        offline_inputs = [
            prepared_directory / f"{number:02d}-{Path(source).resolve().name}"
            for number, source in enumerate(pinned_inputs, 1)
        ]
        offline_input_records = []
        if shard_out and not all(path.is_file() for path in offline_inputs):
            raise Ro1Error("the pinned inputs are not prepared; run this study with --prepare first")
    else:
        offline_inputs, offline_input_records = materialize_offline_inputs(pinned_inputs, prepared_directory)
        if prepare:
            sharding.write_shard(shard_out or ".", STUDY, {"offline_input_records": offline_input_records},
                                 seeds=[], suffix="prepare")
            print(f"RO1 external tools: pinned inputs prepared in {prepared_directory}")
            return None
    rules = sorted(RULE_ROOT.glob("ro1_*.rq"))
    available = {path.stem for path in rules}
    missing = [name for name in REQUIRED_RULES if name not in available]
    if missing:
        raise Ro1Error(f"RO1 ROBOT verification rules are missing: {', '.join(missing)}")

    report_classification = load_report_classification()
    oops_dispositions = load_oops_dispositions()
    mutation_coverage_metrics = (
        {} if shard_out else write_mutation_coverage_csv(OUTPUT_ROOT / "mutation_coverage.csv")
    )

    observations: list[dict[str, Any]] = []
    positions = [position for position, _ in selected]
    if merge_from:
        shards = sharding.read_shards(merge_from, STUDY)
        pairs = sorted(
            (position, record)
            for shard in shards for position, record in zip(shard["data"]["positions"], shard["data"]["cases"])
        )
        if len({position for position, _ in pairs}) != len(pairs):
            raise RuntimeError("shards ran the same sampled case twice")
        observations = [record for _, record in pairs]
        samples = [all_samples[position] for position, _ in pairs]
        try:
            offline_input_records = sharding.read_shards(merge_from, STUDY, suffix="prepare")[0]["data"]["offline_input_records"]
        except FileNotFoundError:
            offline_input_records = []
    for index, case in enumerate([] if merge_from else samples, 1):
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
        w5_w6_w7 = _evaluate_w5_w6_w7(
            generated=generated,
            case_root=case_root,
            baseline=baseline,
            class_uri=case.class_uri,
        )
        report_path = case_root / "baseline" / "report.tsv"
        report_finding_count = (
            max(0, len(report_path.read_text(encoding="utf-8").splitlines()) - 1)
            if report_path.is_file()
            else None
        )
        report_classified = (
            classify_report_findings(parse_robot_report_tsv(report_path), report_classification)
            if report_path.is_file()
            else None
        )
        report_custom_profile = None
        if report_path.is_file():
            custom = run_robot_report(
                source=case_root / "baseline" / "merged.owl",
                output_path=case_root / "baseline" / "report_custom_profile.tsv",
                profile=REPORT_CUSTOM_PROFILE,
            )
            custom_classified = classify_report_findings(custom["counts"], report_classification)
            report_custom_profile = {
                "status": custom["status"],
                "in_scope_findings": custom_classified["in_scope_findings"],
                "agrees_with_default_profile": (
                    custom["status"] == "complete"
                    and custom_classified["in_scope_findings"] == report_classified["in_scope_findings"]
                ),
            }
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
        oops_classified = classify_oops_pitfalls(oops.get("pitfall_codes") or [], oops_dispositions)
        record.update(
            status="complete",
            baseline=baseline,
            baseline_reasoning=reasoning,
            robot_report_finding_count=report_finding_count,
            robot_report_classified=report_classified,
            robot_report_custom_profile=report_custom_profile,
            mutations=mutations,
            oops=oops,
            oops_classified=oops_classified,
            w5_w6_w7=w5_w6_w7,
        )
        observations.append(record)
        print(f"RO1 external tools: {index}/{len(samples)}")

    if shard_out:
        sharding.write_shard(shard_out, STUDY, {"positions": positions, "cases": observations},
                             seeds=sorted({case.seed for case in samples}))
        print(f"RO1 external tools shard written: {len(observations)} case(s) to {shard_out}")
        return None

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

    # W1: per-check classification of ROBOT `report` findings.
    report_findings_by_category: dict[str, int] = {}
    report_unclassified_checks: set[str] = set()
    report_in_scope_findings = 0
    custom_profile_ran = 0
    custom_profile_agreeing = 0
    for item in observations:
        classified = item.get("robot_report_classified")
        if classified is None:
            continue
        for category, subtotal in classified["findings_by_category"].items():
            report_findings_by_category[category] = report_findings_by_category.get(category, 0) + subtotal
        report_unclassified_checks.update(classified["unclassified_checks"])
        report_in_scope_findings += classified["in_scope_findings"]
        custom_profile = item.get("robot_report_custom_profile")
        if custom_profile is not None and custom_profile["status"] == "complete":
            custom_profile_ran += 1
            if custom_profile["agrees_with_default_profile"]:
                custom_profile_agreeing += 1

    # W2: registered disposition of every OOPS! pitfall observed on a baseline.
    oops_pitfalls_observed: set[str] = set()
    oops_unregistered_pitfalls: set[str] = set()
    oops_in_scope_pitfalls: set[str] = set()
    oops_absent_by_construction_pitfalls: set[str] = set()
    for item in observations:
        classified = item.get("oops_classified")
        if classified is None:
            continue
        oops_pitfalls_observed.update(entry["code"] for entry in classified["pitfalls"])
        oops_unregistered_pitfalls.update(classified["unregistered_pitfalls"])
        oops_in_scope_pitfalls.update(classified["in_scope_pitfalls"])
        oops_absent_by_construction_pitfalls.update(classified["absent_by_construction_pitfalls"])

    # Principle 3 (unknown input fails the study): an unclassified ROBOT check
    # or an unregistered OOPS! pitfall is a registration gap, not a tool
    # hiccup, so it is never folded into the ordinary "pending" path below.
    registration_gap = bool(report_unclassified_checks) or bool(oops_unregistered_pitfalls)
    in_scope_defect_observed = (
        report_in_scope_findings > 0
        or bool(oops_in_scope_pitfalls)
        or bool(oops_absent_by_construction_pitfalls)
    )

    # W5/W6/W7 aggregation.
    def w567(item: dict[str, Any]) -> dict[str, Any]:
        return item.get("w5_w6_w7") or {}

    complete_observations = [item for item in observations if item.get("status") == "complete"]
    robot_diff_compared = sum(
        1 for item in complete_observations
        if w567(item).get("conversion_diff", {}).get("status") in {"identical", "different"}
    )
    robot_diff_agreeing = sum(
        1 for item in complete_observations
        if w567(item).get("conversion_diff_agrees_with_rdflib") is True
    )
    robot_diff_disagreements = sum(
        1 for item in complete_observations
        if w567(item).get("conversion_diff_agrees_with_rdflib") is False
    )
    reduce_ran = sum(1 for item in complete_observations if w567(item).get("reduce", {}).get("status") == "complete")
    reduce_redundant_total = sum(
        w567(item).get("redundant_axioms") or 0
        for item in complete_observations
        if w567(item).get("redundant_axioms") is not None
    )
    reduce_redundant_template_inherited_total = sum(
        w567(item).get("redundant_axioms_template_inherited") or 0
        for item in complete_observations
        if w567(item).get("redundant_axioms_template_inherited") is not None
    )
    reduce_redundant_other_total = sum(
        w567(item).get("redundant_axioms_other") or 0
        for item in complete_observations
        if w567(item).get("redundant_axioms_other") is not None
    )
    inferred_equivalence_violations = sum(
        1 for item in complete_observations if w567(item).get("inferred_equivalence_violation") is True
    )
    elk_ran = sum(1 for item in complete_observations if w567(item).get("elk", {}).get("status") == "complete")
    reasoner_compared = sum(
        1 for item in complete_observations if w567(item).get("reasoner_agreement") is not None
    )
    reasoner_agreeing = sum(
        1 for item in complete_observations if w567(item).get("reasoner_agreement") is True
    )
    reasoner_divergences_unexpected = sum(
        1 for item in complete_observations if w567(item).get("reasoner_agreement") is False
    )
    elk_axioms_skipped_total = sum(
        w567(item).get("elk_axioms_skipped") or 0
        for item in complete_observations
        if w567(item).get("elk_axioms_skipped") is not None
    )
    w567_defect_observed = (
        robot_diff_disagreements > 0
        or reduce_redundant_other_total > 0
        or inferred_equivalence_violations > 0
        or reasoner_divergences_unexpected > 0
    )
    w567_incomplete = any(
        w567(item).get("conversion_diff", {}).get("status") == "incomplete"
        or w567(item).get("reduce", {}).get("status") == "incomplete"
        or w567(item).get("reduce_diff", {}).get("status") == "incomplete"
        or w567(item).get("el_filter", {}).get("status") == "incomplete"
        or w567(item).get("elk", {}).get("status") == "incomplete"
        or w567(item).get("hermit_comparison", {}).get("status") == "incomplete"
        or w567(item).get("reasoner_diff", {}).get("status") == "incomplete"
        for item in complete_observations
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
        or w567_incomplete
    )
    full_sample = len(samples) == len(seeds) * SAMPLE_CASES_PER_SEED
    core_pass = (
        bool(samples)
        and baseline_complete == len(samples)
        and hermit_consistent == len(samples)
        and verify_clean == len(samples)
        and all(value == len(samples) for value in detected.values())
        and not in_scope_defect_observed
        and not w567_defect_observed
        and custom_profile_ran > 0
        and custom_profile_agreeing == custom_profile_ran
        and reduce_ran > 0
        and elk_ran > 0
    )
    verdict = (
        "not_supported"
        if registration_gap
        else "supported"
        if full_sample and core_pass
        else "pending"
        if tool_incomplete or not full_sample
        else "not_supported"
    )
    metrics = {
        "registered_seed_sample": len(seeds) * SAMPLE_CASES_PER_SEED,
        "executed_sample": len(samples),
        "robot_baseline_complete_and_isomorphic": baseline_complete,
        "robot_verify_clean_baselines": verify_clean,
        "hermit_consistent_baselines": hermit_consistent,
        "hermit_entailment_recall_one": entailment_recall_one,
        "baseline_unsatisfiable_named_class_count": baseline_unsatisfiable_named_classes,
        "registered_mutations": len(MUTATION_MATRIX),
        "mutation_detected_by_operator": detected,
        "mutation_operators_fully_detected": sum(
            1 for spec in MUTATION_MATRIX if detected[spec["name"]] == len(samples)
        ),
        "hermit_unsatisfiable_mutations_detected": detected.get("unsatisfiable_class"),
        "mutation_controls_incomplete": mutation_incomplete,
        "rule_attributions_exclusive": exclusive_attribution,
        "rule_attributions_expected": rule_detector_count * len(samples),
        "oops_complete": oops_complete,
        "oops_diagnostic_only": True,
        "robot_report_finding_count": sum(
            item.get("robot_report_finding_count") or 0 for item in observations
        ),
        "robot_report_findings_by_category": report_findings_by_category,
        "robot_report_in_scope_findings": report_in_scope_findings,
        "robot_report_unclassified_checks": sorted(report_unclassified_checks),
        "robot_report_custom_profile_ran": custom_profile_ran,
        "robot_report_custom_profile_agreeing": custom_profile_agreeing,
        "oops_pitfalls_observed": sorted(oops_pitfalls_observed),
        "oops_pitfalls_unregistered": sorted(oops_unregistered_pitfalls),
        "oops_in_scope_pitfalls": sorted(oops_in_scope_pitfalls),
        "oops_absent_by_construction_pitfalls": sorted(oops_absent_by_construction_pitfalls),
        **mutation_coverage_metrics,
        "robot_diff_compared": robot_diff_compared,
        "robot_diff_agreeing_with_rdflib": robot_diff_agreeing,
        "robot_diff_disagreements": robot_diff_disagreements,
        "reduce_ran": reduce_ran,
        "reduce_redundant_axioms": reduce_redundant_total,
        "reduce_redundant_axioms_template_inherited": reduce_redundant_template_inherited_total,
        "reduce_redundant_axioms_other": reduce_redundant_other_total,
        "inferred_equivalence_violations": inferred_equivalence_violations,
        "elk_ran": elk_ran,
        "reasoner_agreement_rate": (reasoner_agreeing / reasoner_compared) if reasoner_compared else None,
        "reasoner_divergences_expected": 0,
        "reasoner_divergences_unexpected": reasoner_divergences_unexpected,
        "elk_axioms_skipped": elk_axioms_skipped_total,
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
        seeds=seeds,
        limitations=[
            "ROBOT/HermiT receive import-free copies of the pinned files so mutable remote imports cannot change the registered input set; removed import IRIs are recorded below.",
            "Every OOPS! pitfall carries a registered disposition (diagnostic_packaging, diagnostic_isolated_scan_artifact, absent_by_construction or in_scope), cited against the OOPS! catalogue paper and, where relevant, whether the pitfall is one of the 32 the tool automates; an observed pitfall with no registered disposition, or a registered in_scope or absent_by_construction disposition, fails the study rather than being waved through as diagnostic noise. Three of the four in_scope pitfalls (P14, P16, P23) are not automated by OOPS! at all (confirmed empirically for P14 by submitting a real allValuesFrom-misusing mutant to the live service), so RO1's actual protection against those defect classes is the mutation-operator matrix (W3), not the OOPS! scan.",
            "HermiT is invoked through the pinned ROBOT workflow; the workflow result and the reasoner result are recorded separately.",
            "External-tool checks use two registered outputs per seed rather than all inexpensive cases.",
            "The SPARQL rules read the generated module in isolation, so filler-category defects are caught by the independent signature oracle rather than by ROBOT verify.",
            "Mutation controls are a full single-fault enumeration over the registered four-triple restriction shape (14 fault kinds, each applied once to the hasQuality restriction and once to the participantIn restriction) plus 2 class-level operators, 30 operators in total; this establishes sensitivity to that registered set and its catalogue mapping, not an estimate of the defect rate in unseen implementations. The mapping only reaches 4 of the 40 published pitfalls (P14, P16, P23, P40) as expressible in this generator's single-restriction grammar (see mutation_coverage.csv); perturbations that are provably semantically identical to the unmutated module (blank-node relabelling, triple reordering, CURIE-vs-full-IRI choice, or duplicating an already-asserted restriction) are excluded from the operator set rather than run and treated as coincidental non-survivors (see mutation_operators.yaml's excluded_as_equivalent table).",
            "ROBOT `report` findings are classified against a registered per-check table (in_scope / packaging / reference_data / not_applicable) derived from the pinned jar's own report_queries and default profile; only in_scope findings are candidate RO1 defects, and an unclassified check name fails the study.",
            "`robot diff` cross-checks only the conversion round trip rdflib already compares on the sample tier; a second, registered pair was not available at this tier (see preregistration.yaml's W6 note), so `robot_diff_compared` counts that one pair per case.",
            "`reduce` never reports what it removed, so `reduce_redundant_axioms` is read from a second `robot diff` between the pre- and post-reduce merged ontology. A redundant axiom is split into `reduce_redundant_axioms_template_inherited` (diagnostic: exactly one of the module's own hasQuality/participantIn restriction triples on its own class, redundant only because the class's registered PCA RDL ancestry already carries the identical restriction -- expected whenever the module explicitly restates something its superclass chain already entails, since the module is designed to remain self-contained even when scanned in isolation) and `reduce_redundant_axioms_other` (in_scope: anything else reduce removes, which the fixed four-triple grammar cannot explain and which still fails the study; see ro1_decisions.yaml's w7_reduce_redundancy_disposition).",
            "The ELK/HermiT comparison pre-filters the merged closure to the OWL 2 EL fragment (removing owl:allValuesFrom restrictions, the only non-EL construct found in the pinned reference ontologies) before either reasoner runs, because ELK silently carries non-EL axioms through without a skipped-axiom warning; both reasoners then materialise only entailed subclass axioms over the identical filtered input, and a single robot diff decides agreement.",
        ],
    )
    return metrics, verdict


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample-limit", type=int, default=None)
    parser.add_argument("--sample-positions", default=None, help="comma-separated positions in the sampled list")
    parser.add_argument("--prepare", action="store_true", help="copy the pinned inputs once, for the workers to share")
    sharding.add_arguments(parser)
    args = parser.parse_args()
    result = execute(
        args.sample_limit, sample_positions=args.sample_positions, shard_out=args.shard_out,
        merge_from=args.merge_from, prepare=args.prepare,
    )
    if result is None:
        return 0
    metrics, verdict = result
    print(f"RO1 external tools: {verdict}; sample={metrics['executed_sample']}")
    return 0 if verdict in {"supported", "pending"} else 1


if __name__ == "__main__":
    from validation.common.run_log import run_logged

    try:
        raise SystemExit(run_logged("ro1_external_tool_checks", main))
    except (Ro1Error, FileNotFoundError) as error:
        print(f"RO1 external-tool evaluation failed: {error}", file=sys.stderr)
        raise SystemExit(2)
