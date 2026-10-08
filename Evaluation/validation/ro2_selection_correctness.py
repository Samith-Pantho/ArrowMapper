#!/usr/bin/env python3
"""Compare every live guided-selection response with the pinned-file oracle."""

from __future__ import annotations

import argparse
import os
import statistics
import sys
from pathlib import Path
from typing import Any

EVALUATION_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = EVALUATION_ROOT.parent
PACKAGE_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common import sharding
from validation.common.evidence import write_evidence
from validation.common.ro1 import build_registered_cases, load_population, registered_seed_book
from validation.common.ro1_api import Ro1ApiClient, write_download
from validation.common.ro2 import (
    compare_offered_classes,
    compare_selection,
    licensed_properties_with_template,
    offered_classes,
)


OUTPUT = PACKAGE_ROOT / "outputs" / "ro2" / "selection_correctness.json"
STUDY_ID = "E-RO2"
STUDY = "ro2_selection_correctness"


def boundary_control(
    name: str,
    seed: int,
    term: Any,
    expected: tuple[set[str], set[str]],
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Record one end of the decision-set range, by name, from an already-fetched response.

    A control over an empty decision set is worth nothing: an empty expectation
    compared with an empty response passes without the comparison having been
    exercised at all, which is how a degenerate control reports success. `pass`
    therefore requires a non-empty decision set as well as agreement, so a
    ranking that collapses to zero fails loudly instead of passing vacuously.
    """
    qualities, activities = expected
    comparison = compare_selection(qualities, activities, payload)
    non_empty = bool(qualities or activities)
    return {
        "name": name,
        "seed": seed,
        "class_uri": term.uri,
        "class_label": term.label,
        "quality_count": len(qualities),
        "activity_count": len(activities),
        "decision_set_size": len(qualities) + len(activities),
        "non_empty": non_empty,
        "pass": comparison["pass"] and non_empty,
        "comparison": comparison,
    }


def batches(values: list, size: int) -> list[list]:
    if size <= 0:
        raise ValueError("RO2 template batch size must be greater than zero")
    return [values[index : index + size] for index in range(0, len(values), size)]


def should_report_progress(completed: int, total: int, interval: int = 100) -> bool:
    return completed == total or completed % interval == 0


def execute(
    *, class_limit: int | None = None, seed_limit: int | None = None, seed_indexes: str | None = None,
    shard_out: str | None = None, merge_from: str | None = None,
) -> tuple[dict, str] | None:
    population, oracle = load_population(REPO_ROOT)
    population.assert_registered_counts()
    all_seeds = registered_seed_book(PACKAGE_ROOT).for_group("ro2")
    classes = (
        population.equipment_classes[:class_limit]
        if class_limit is not None
        else population.equipment_classes
    )
    if merge_from:
        shards = sharding.read_shards(merge_from, STUDY)
        sharding.merged_seeds(shards)
        rank = {seed: position for position, seed in enumerate(all_seeds)}
        # The wrong-class control is judged on whichever seed is installed last, so the shard that ran the
        # last seed is the one whose live control stands in for the whole run.
        last = max(shards, key=lambda shard: max(rank[seed] for seed in shard["seeds"]))
        sessions = [shard["data"]["api"] for shard in shards]
        collected = {
            "observations": sharding.order_by_seed(
                [item for shard in shards for item in shard["data"]["observations"]], all_seeds
            ),
            "offered_class_results": sharding.order_by_seed(
                [item for shard in shards for item in shard["data"]["offered_class_results"]], all_seeds
            ),
            "boundary_control_results": sharding.order_by_seed(
                [item for shard in shards for item in shard["data"]["boundary_control_results"]], all_seeds
            ),
            "template_load_count": sum(shard["data"]["template_load_count"] for shard in shards),
            "mismatch_control": last["data"]["mismatch_control"],
            "api": {
                role: {key: sum(session[role].get(key, 0) for session in sessions) for key in sessions[0][role]}
                for role in ("administrator", "engineer")
            },
        }
        seeds = sorted((seed for shard in shards for seed in shard["seeds"]), key=lambda seed: rank[seed])
        return _aggregate(population, all_seeds, seeds, classes, collected)

    pool = all_seeds[:seed_limit] if seed_limit is not None else all_seeds
    chosen = [(position, seed) for position, seed in sharding.select(all_seeds, seed_indexes) if seed in pool]
    if not chosen or not classes:
        raise ValueError("RO2 selection requires at least one seed and one equipment class")
    collected = _collect(population, oracle, all_seeds, chosen, classes)
    if shard_out:
        sharding.write_shard(shard_out, STUDY, collected, seeds=collected["seeds"])
        print(f"RO2 selection shard written: {len(collected['seeds'])} seed(s) to {shard_out}")
        return None
    return _aggregate(population, all_seeds, [seed for _, seed in chosen], classes, collected)


def _collect(
    population: Any, oracle: Any, all_seeds: list[int], chosen: list[tuple[int, int]], classes: list[Any],
) -> dict[str, Any]:
    """Install each chosen seed's template on this stack and compare every class's live response."""
    seeds = [seed for _, seed in chosen]
    if not seeds or not classes:
        raise ValueError("RO2 selection requires at least one seed and one equipment class")
    # Two sessions, because the application divides these endpoints by role and
    # RO2's subject is the engineer, not the administrator. The administrator
    # defines and installs the template (`generate`, `download`, `load`, and the
    # named-graph inventory are all administrator-only); the engineer reads what
    # the editor then offers. `mapped-classes-with-labels` refuses an
    # administrator outright, and `class-mappings` accepts either role but is
    # asked as the engineer so the measurement describes the role the claim is
    # about.
    client = Ro1ApiClient.from_environment()
    client.login_fixture_admin()
    engineer = Ro1ApiClient.from_environment()
    engineer.login_fixture_user()
    # The offered class list is read from the whole store, so a graph left behind
    # by another objective would be indistinguishable from this study's own
    # uploads: its classes would be offered without this template licensing them,
    # and classes this template licenses would appear even if the install failed.
    # run_validations.sh drops the evaluation's graphs after each objective so a
    # combined run still satisfies this.
    residual_graphs = sorted(
        item["named_graph"]
        for item in client.named_graphs()
        if item.get("type") == "custom"
    )
    if residual_graphs:
        raise ValueError(
            "RO2 selection correctness requires a validation GraphDB without custom "
            f"graphs; found {residual_graphs}. Run clear_validation_graphs.py first."
        )
    all_cases = build_registered_cases(population, all_seeds)
    cases_by_seed = {
        seed: [case for case in all_cases if case.seed == seed] for seed in all_seeds
    }
    template_batch_size = int(os.environ.get("ARROWMAPPER_RO2_TEMPLATE_BATCH_SIZE", "20"))
    if template_batch_size <= 0:
        raise ValueError("ARROWMAPPER_RO2_TEMPLATE_BATCH_SIZE must be greater than zero")
    template_load_count = 0
    total_scenarios = len(classes) * len(seeds)
    completed_scenarios = 0
    observations = []
    offered_class_results: list[dict] = []
    boundary_control_results: list[dict] = []
    for seed_index, seed in chosen:
        seed_cases = cases_by_seed[seed]
        seed_batches = batches(seed_cases, template_batch_size)
        for batch_index, batch in enumerate(seed_batches, 1):
            print(
                f"RO2 template load: seed {seed_index}/{len(all_seeds)}, "
                f"batch {batch_index}/{len(seed_batches)}",
                flush=True,
            )
            generated = client.generate(
                name=f"validation-ro2-template-{seed}-batch-{batch_index:03d}",
                mapped_classes=[case.as_api_mapping() for case in batch],
            )
            content, _ = client.download(str(generated["file_id"]))
            artifact = write_download(
                PACKAGE_ROOT
                / "outputs"
                / "ro2"
                / "artifacts"
                / f"template-{seed}-batch-{batch_index:03d}.ttl",
                content,
            )
            client.load_file(
                artifact,
                named_graph=(
                    f"urn:arrowmapper:validation:ro2:template:{seed}:batch:{batch_index:03d}"
                ),
                source="RO2 guided-selection registered template batch",
            )
            template_load_count += 1
        template_by_class = {case.class_uri: case for case in seed_cases}
        # The class list is the first thing the guided editor offers, before any
        # quality or activity is visible, so it is measured per seed once the
        # whole template is installed: one request, not one per class.
        offered_comparison = compare_offered_classes(
            offered_classes(template_by_class), engineer.mapped_classes_with_labels()
        )
        offered_class_results.append({"seed": seed, **offered_comparison})
        expected_by_class = {
            term.uri: licensed_properties_with_template(
                oracle, population, term.uri, template_by_class
            )
            for term in classes
        }
        # Both ends of the decision-set range, named in the evidence so a reader
        # can check the extremes without scanning every scenario. The ranking
        # uses the template-aware set the engineer actually sees: the pinned
        # source asserts no `hasQuality` or `participantIn` restriction on any
        # equipment class, so ranking on the source alone is uniformly zero and
        # designates nothing. Ranking per seed is required rather than
        # convenient, because which class sits at each end depends on that
        # seed's selections.
        ranked_by_size = sorted(
            classes,
            key=lambda term: (
                len(expected_by_class[term.uri][0]) + len(expected_by_class[term.uri][1]),
                term.uri,
            ),
        )
        for control_name, control_term in (
            ("smallest_decision_set", ranked_by_size[0]),
            ("largest_decision_set", ranked_by_size[-1]),
        ):
            boundary_control_results.append(
                boundary_control(
                    control_name,
                    seed,
                    control_term,
                    expected_by_class[control_term.uri],
                    engineer.class_mappings(control_term.uri),
                )
            )
        for term in classes:
            response = engineer.class_mappings(term.uri)
            expected_qualities, expected_activities = expected_by_class[term.uri]
            comparison = compare_selection(expected_qualities, expected_activities, response)
            observations.append(
                {
                    "seed": seed,
                    "class_uri": term.uri,
                    "class_label": term.label,
                    "expected_quality_count": len(expected_qualities),
                    "expected_activity_count": len(expected_activities),
                    **comparison,
                }
            )
            completed_scenarios += 1
            if should_report_progress(completed_scenarios, total_scenarios):
                print(
                    f"RO2 selection correctness: "
                    f"{completed_scenarios}/{total_scenarios}",
                    flush=True,
                )

    # The mismatch control compares one class response to another class's
    # oracle. Choose a pair whose licensed sets really differ, otherwise the
    # control would not be capable of failing.
    # The last installed seed remains active for the deliberate wrong-class
    # oracle control.
    mismatch_control = {
        "seed": seeds[-1],
        "detected": False,
        "reason": "no distinct decision sets found",
    }
    for left in classes:
        for right in classes:
            if left.uri == right.uri or expected_by_class[left.uri] == expected_by_class[right.uri]:
                continue
            wrong_q, wrong_a = expected_by_class[right.uri]
            result = compare_selection(wrong_q, wrong_a, engineer.class_mappings(left.uri))
            mismatch_control = {
                "seed": seeds[-1],
                "requested_class": left.uri,
                "oracle_class": right.uri,
                "detected": not result["pass"],
            }
            break
        if mismatch_control["detected"]:
            break

    return {
        "seeds": [int(seed) for seed in seeds],
        "observations": observations,
        "offered_class_results": offered_class_results,
        "boundary_control_results": boundary_control_results,
        "template_load_count": template_load_count,
        "mismatch_control": mismatch_control,
        "api": {
            "administrator": {
                "login_count": client.login_count, "token_refresh_count": client.token_refresh_count,
                "reauthentication_count": client.reauthentication_count,
                "unexpected_401_count": client.unexpected_401_count,
                "load_count": client.load_count, "load_retry_count": client.load_retry_count,
            },
            "engineer": {
                "login_count": engineer.login_count, "token_refresh_count": engineer.token_refresh_count,
                "reauthentication_count": engineer.reauthentication_count,
                "unexpected_401_count": engineer.unexpected_401_count,
            },
        },
    }


def _aggregate(
    population: Any, all_seeds: list[int], seeds: list[int], classes: list[Any], collected: dict[str, Any],
) -> tuple[dict, str]:
    observations = collected["observations"]
    offered_class_results = collected["offered_class_results"]
    boundary_control_results = collected["boundary_control_results"]
    template_load_count = collected["template_load_count"]
    mismatch_control = collected["mismatch_control"]
    api = collected["api"]
    template_batch_size = int(os.environ.get("ARROWMAPPER_RO2_TEMPLATE_BATCH_SIZE", "20"))
    unguided_quality_count = len(population.qualities)
    unguided_activity_count = len(population.activities)
    quality_totals = {"true_positive": 0, "false_positive": 0, "false_negative": 0}
    activity_totals = {"true_positive": 0, "false_positive": 0, "false_negative": 0}
    decision_sets_by_class = {
        term.uri: {
            "class_uri": term.uri,
            "class_label": term.label,
            "without_guidance": {
                "quality_count": unguided_quality_count,
                "activity_count": unguided_activity_count,
                "total": unguided_quality_count + unguided_activity_count,
            },
            "with_guidance_by_seed": [],
        }
        for term in classes
    }
    failures = 0
    for item in observations:
        for name, totals in (("quality", quality_totals), ("activity", activity_totals)):
            for metric in totals:
                totals[metric] += int(item[name][metric])
        if not item["pass"]:
            failures += 1
        decision_sets_by_class[item["class_uri"]]["with_guidance_by_seed"].append(
            {
                "seed": item["seed"],
                "quality_count": item["expected_quality_count"],
                "activity_count": item["expected_activity_count"],
                "total": item["expected_quality_count"] + item["expected_activity_count"],
            }
        )
    offered_class_failures = sum(not item["pass"] for item in offered_class_results)

    def aggregate(totals: dict[str, int]) -> dict[str, float | int]:
        actual = totals["true_positive"] + totals["false_positive"]
        expected = totals["true_positive"] + totals["false_negative"]
        return {
            **totals,
            "precision": totals["true_positive"] / actual if actual else 1.0,
            "recall": totals["true_positive"] / expected if expected else 1.0,
        }

    complete = len(classes) == len(population.equipment_classes) and sharding.is_complete(seeds, all_seeds)
    decision_set_sizes = []
    for item in decision_sets_by_class.values():
        guided = item["with_guidance_by_seed"]
        totals = [entry["total"] for entry in guided]
        activity_counts = [entry["activity_count"] for entry in guided]
        decision_set_sizes.append(
            {
                **item,
                "with_guidance_summary": {
                    "minimum": min(totals) if totals else None,
                    "median": statistics.median(totals) if totals else None,
                    "maximum": max(totals) if totals else None,
                },
                "reduction_summary": {
                    "minimum": item["without_guidance"]["total"] - max(totals) if totals else None,
                    "median": (
                        item["without_guidance"]["total"] - statistics.median(totals)
                        if totals
                        else None
                    ),
                    "maximum": item["without_guidance"]["total"] - min(totals) if totals else None,
                },
                "seeds_with_no_licensed_activities": sum(
                    count == 0 for count in activity_counts
                ),
            }
        )
    all_guided_sizes = [
        entry["total"]
        for item in decision_set_sizes
        for entry in item["with_guidance_by_seed"]
    ]
    controls_pass = bool(boundary_control_results) and all(
        item["pass"] for item in boundary_control_results
    )
    offered_classes_pass = bool(offered_class_results) and offered_class_failures == 0
    correctness_pass = (
        failures == 0 and bool(observations) and controls_pass and offered_classes_pass
    )
    verdict = (
        "not_supported"
        if failures or not controls_pass or offered_class_failures
        else "supported"
        if complete and mismatch_control["detected"]
        else "pending"
    )
    metrics = {
        "registered_classes": len(population.equipment_classes),
        "evaluated_classes": len(classes),
        "registered_seeds": len(all_seeds),
        "evaluated_seeds": len(seeds),
        "registered_scenarios": len(population.equipment_classes) * len(all_seeds),
        "evaluated_scenarios": len(observations),
        "template_batch_size": template_batch_size,
        "template_load_count": template_load_count,
        "failing_scenarios": failures,
        "quality": aggregate(quality_totals),
        "activity": aggregate(activity_totals),
        "class_seed_scenarios_with_no_licensed_activities": sum(
            item["seeds_with_no_licensed_activities"] for item in decision_set_sizes
        ),
        "classes_with_no_licensed_activities_in_any_seed": sum(
            item["seeds_with_no_licensed_activities"] > 0 for item in decision_set_sizes
        ),
        "guided_decision_set_size_summary": {
            "minimum": min(all_guided_sizes) if all_guided_sizes else None,
            "median": statistics.median(all_guided_sizes) if all_guided_sizes else None,
            "maximum": max(all_guided_sizes) if all_guided_sizes else None,
        },
        "unguided_decision_set_size": {
            "quality_count": unguided_quality_count,
            "activity_count": unguided_activity_count,
            "total": unguided_quality_count + unguided_activity_count,
        },
        "decision_set_sizes_by_class": decision_set_sizes,
        "offered_class_list": {
            "seeds_measured": len(offered_class_results),
            "failing_seeds": offered_class_failures,
            "precision": min(
                (item["precision"] for item in offered_class_results), default=1.0
            ),
            "recall": min((item["recall"] for item in offered_class_results), default=1.0),
            "label_accuracy": min(
                (item["label_accuracy"] for item in offered_class_results), default=1.0
            ),
            "by_seed": offered_class_results,
        },
        "mismatch_control": mismatch_control,
        "boundary_controls": boundary_control_results,
        "complete": complete,
        "pass": correctness_pass and mismatch_control["detected"],
        # Reported per session, since the two roles renew independently and a
        # run that degraded into repeated password logins on either one has to
        # be visible rather than averaged away.
        "api_token_refresh_count": api["administrator"]["token_refresh_count"] + api["engineer"]["token_refresh_count"],
        "api_reauthentication_count": (
            api["administrator"]["reauthentication_count"] + api["engineer"]["reauthentication_count"]
        ),
        "api_unexpected_401_count": (
            api["administrator"]["unexpected_401_count"] + api["engineer"]["unexpected_401_count"]
        ),
        "api_load_count": api["administrator"]["load_count"],
        "api_load_retry_count": api["administrator"]["load_retry_count"],
        "api_sessions": {
            "administrator": {"role": "admin", **api["administrator"]},
            "engineer": {"role": "user", **api["engineer"]},
        },
    }
    write_evidence(
        OUTPUT,
        study_id=STUDY_ID,
        observations=observations,
        metrics=metrics,
        verdict_value=verdict,
        seeds=seeds,
        limitations=(
            "Synthetic registered repetitions do not measure engineer behaviour or usability.",
            "The oracle and result are bounded to the pinned PCA RDL/IDO files.",
        ),
    )
    return metrics, verdict


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--class-limit", type=int)
    parser.add_argument("--seed-limit", type=int)
    sharding.add_arguments(parser)
    args = parser.parse_args()
    result = execute(
        class_limit=args.class_limit, seed_limit=args.seed_limit, seed_indexes=args.seed_indexes,
        shard_out=args.shard_out, merge_from=args.merge_from,
    )
    if result is None:
        return 0
    metrics, verdict = result
    print(
        f"RO2 selection: {metrics['evaluated_scenarios']} scenarios, "
        f"{metrics['failing_scenarios']} failures, "
        f"offered class list {metrics['offered_class_list']['failing_seeds']} failing seed(s), "
        f"verdict={verdict}"
    )
    return 1 if verdict == "not_supported" else 0


if __name__ == "__main__":
    from validation.common.run_log import run_logged

    raise SystemExit(run_logged("ro2_selection_correctness", main))
