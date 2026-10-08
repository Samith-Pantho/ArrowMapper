#!/usr/bin/env python3
"""Exercise generated files through isolated GraphDB and the existing retrieval API."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

EVALUATION_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = EVALUATION_ROOT.parent
PACKAGE_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.clear_validation_graphs import clear_custom_graphs
from validation.common import sharding
from validation.common.run_log import event, track
from validation.common.evidence import write_evidence
from validation.common.ro1 import (
    HAS_QUALITY,
    PARTICIPANT_IN,
    Ro1Error,
    evaluate_generated_graph,
    expected_restrictions,
    graph_restrictions,
    inherited_source_restrictions,
    load_case_manifest,
    load_population,
    precision_recall,
    registered_seed_book,
)
from validation.common.ro1_api import Ro1ApiClient


OUTPUT_ROOT = PACKAGE_ROOT / "outputs" / "ro1"
CASE_MANIFEST = OUTPUT_ROOT / "case_manifest.json"
ARTIFACT_ROOT = OUTPUT_ROOT / "artifacts" / "generated"
STUDY = "ro1_all_class_roundtrip"


def _api_restrictions(response: dict[str, Any]) -> set[tuple[str, str]]:
    values = {(HAS_QUALITY, str(item["quality"])) for item in response.get("qualities", [])}
    values.update(
        (PARTICIPANT_IN, str(item["activity"])) for item in response.get("activities", [])
    )
    return values


def execute(
    limit: int | None = None, *, seed_indexes: str | None = None, shard_out: str | None = None,
    merge_from: str | None = None,
) -> tuple[dict[str, Any], str] | None:
    population, oracle = load_population(REPO_ROOT)
    population.assert_registered_counts()
    seeds = registered_seed_book(PACKAGE_ROOT).for_group("ro1")
    all_cases = load_case_manifest(CASE_MANIFEST)
    cases = all_cases[:limit] if limit is not None else all_cases
    if seed_indexes is not None:
        wanted = {seed for _, seed in sharding.select(seeds, seed_indexes)}
        cases = [case for case in cases if case.seed in wanted]
    if merge_from:
        shards = sharding.read_shards(merge_from, STUDY)
        sharding.merged_seeds(shards)
        rank = {seed: position for position, seed in enumerate(seeds)}
        merged_counters: dict[str, int] = {}
        for shard in shards:
            for key, value in shard["data"]["counters"].items():
                merged_counters[key] = merged_counters.get(key, 0) + value
        first = shards[0]["data"]
        collected = {
            "observations": sharding.order_by_seed(
                [item for shard in shards for item in shard["data"]["observations"]], seeds
            ),
            "core_before": first["core_before"],
            "core_after": first["core_after"],
            "changed_core_graphs": sorted({g for shard in shards for g in shard["data"]["changed_core_graphs"]}),
            "counters": merged_counters,
        }
        return _aggregate(collected, all_cases, seeds)
    collected = _collect(population, oracle, cases, all_cases, isolate=bool(shard_out))
    if shard_out:
        sharding.write_shard(shard_out, STUDY, collected, seeds=sorted({case.seed for case in cases}))
        print(f"RO1 round trip shard written: {len(cases)} cases to {shard_out}")
        return None
    return _aggregate(collected, all_cases, seeds)


def _collect(
    population: Any, oracle: Any, cases: list[Any], all_cases: list[Any], isolate: bool,
) -> dict[str, Any]:
    """Round-trip every case on this stack; the aggregate needs only what this returns."""
    client = Ro1ApiClient.from_environment()
    client.login_fixture_admin()

    initial_graphs = client.named_graphs()
    core_graphs = {item["named_graph"] for item in initial_graphs if item.get("type") == "core"}
    initial_custom_graphs = {
        item["named_graph"] for item in initial_graphs if item.get("type") == "custom"
    }
    if not core_graphs:
        raise Ro1Error("validation GraphDB exposes no core ontology graph")
    if initial_custom_graphs:
        raise Ro1Error(
            "RO1 round-trip evaluation requires a fresh validation GraphDB without custom graphs; "
            f"found {sorted(initial_custom_graphs)}"
        )
    print(f"Capturing {len(core_graphs)} core graph digest(s) before RO1 uploads...")
    core_before = {graph: client.named_graph_digest(graph) for graph in sorted(core_graphs)}

    quality_uris = {term.uri for term in population.qualities}
    activity_uris = {term.uri for term in population.activities}
    class_uris = sorted({case.class_uri for case in cases})
    core_closure_expected: dict[str, set[tuple[str, str]]] = {}
    inferred_baseline_expected: dict[str, set[tuple[str, str]]] = {}
    asserted_source_expected: dict[str, set[tuple[str, str]]] = {}
    print(f"Capturing core-closure restrictions for {len(class_uris)} class(es)...")
    for class_uri in track(class_uris, "core-closure restrictions captured"):
        core_values: set[tuple[str, str]] = set()
        for graph_uri in core_graphs:
            core_values.update(graph_restrictions(client.class_graph(graph_uri, class_uri), class_uri))
        core_closure_expected[class_uri] = {
            item
            for item in core_values
            if (item[0] == HAS_QUALITY and item[1] in quality_uris)
            or (item[0] == PARTICIPANT_IN and item[1] in activity_uris)
        }
        inferred_baseline_expected[class_uri] = {
            item
            for item in client.inferred_restrictions_for_class(class_uri)
            if (item[0] == HAS_QUALITY and item[1] in quality_uris)
            or (item[0] == PARTICIPANT_IN and item[1] in activity_uris)
        }
        asserted_source_expected[class_uri] = {
            item
            for item in inherited_source_restrictions(oracle, class_uri)
            if (item[0] == HAS_QUALITY and item[1] in quality_uris)
            or (item[0] == PARTICIPANT_IN and item[1] in activity_uris)
        }
    observations: list[dict[str, Any]] = []
    sentinels: dict[str, tuple[str, str]] = {}
    previous_seed = None

    for index, case in enumerate(track(cases, "GraphDB/API round trip cases"), 1):
        if isolate and previous_seed is not None and case.seed != previous_seed:
            # A divided run measures every seed on a store holding only that seed's uploads, so the result
            # does not depend on how many workers share the seeds.
            event("clearing the previous seed's uploads", seed=previous_seed)
            clear_custom_graphs(client)
            sentinels.clear()
        previous_seed = case.seed
        artifact = ARTIFACT_ROOT / f"{case.case_id}.ttl"
        graph_uri = f"urn:arrowmapper:validation:ro1:seed:{case.seed}"
        record: dict[str, Any] = {
            "case_id": case.case_id,
            "seed": case.seed,
            "class_uri": case.class_uri,
            "named_graph": graph_uri,
            "pass": False,
        }
        if not artifact.is_file():
            record["error"] = "generated artifact is missing"
            observations.append(record)
            continue
        try:
            sentinel_before = None
            sentinel = sentinels.get(graph_uri)
            if sentinel and sentinel[0] != case.class_uri:
                sentinel_before = client.class_graph(graph_uri, sentinel[0])

            load_result = client.load_file(
                artifact,
                named_graph=graph_uri,
                source=f"ArrowMapper RO1 {case.case_id}",
            )
            stored_graph = client.class_graph(graph_uri, case.class_uri)
            graph_result = evaluate_generated_graph(case, stored_graph, population)

            source_expected = asserted_source_expected[case.class_uri]
            core_expected = core_closure_expected[case.class_uri]
            inferred_baseline = inferred_baseline_expected[case.class_uri]
            generated_asserted = expected_restrictions(case)
            expected_api = {
                item
                for item in client.retrievable_restrictions_for_class(case.class_uri)
                if (item[0] == HAS_QUALITY and item[1] in quality_uris)
                or (item[0] == PARTICIPANT_IN and item[1] in activity_uris)
            }
            actual_api = _api_restrictions(client.class_mappings(case.class_uri))
            api_metrics = precision_recall(expected_api, actual_api)
            selection_metrics = precision_recall(generated_asserted, actual_api)

            all_locations = client.restriction_graphs_for_class(case.class_uri)
            custom_locations = all_locations - core_graphs
            contained = custom_locations == {graph_uri}

            unrelated_unchanged = True
            if sentinel_before is not None and sentinel is not None:
                sentinel_after = client.class_graph(graph_uri, sentinel[0])
                unrelated_unchanged = (
                    len(sentinel_before) == len(sentinel_after)
                    and evaluate_generated_graph(
                        next(item for item in all_cases if item.case_id == sentinel[1]),
                        sentinel_after,
                        population,
                    )["actual_digest"]
                    == evaluate_generated_graph(
                        next(item for item in all_cases if item.case_id == sentinel[1]),
                        sentinel_before,
                        population,
                    )["actual_digest"]
                )

            record.update(
                {
                "load_result": load_result,
                "graph": graph_result,
                "api": {
                    **api_metrics,
                    "asserted_source_count": len(source_expected),
                    "core_closure_count": len(core_expected),
                    "inferred_baseline_count": len(inferred_baseline),
                    "generated_asserted_count": len(generated_asserted),
                    "registered_selection_recall": selection_metrics["recall"],
                    "asserted_source_is_baseline_subset": source_expected <= inferred_baseline,
                    "expected_count": len(expected_api),
                    "actual_count": len(actual_api),
                    "missing": sorted([list(item) for item in expected_api - actual_api]),
                    "unexpected": sorted([list(item) for item in actual_api - expected_api]),
                },
                "restriction_graphs": sorted(all_locations),
                "custom_graph_containment": contained,
                "unrelated_class_unchanged": unrelated_unchanged,
                "pass": (
                    graph_result["pass"]
                    and api_metrics["precision"] == 1.0
                    and api_metrics["recall"] == 1.0
                    and selection_metrics["recall"] == 1.0
                    and contained
                    and unrelated_unchanged
                ),
                }
            )
            sentinels.setdefault(graph_uri, (case.class_uri, case.case_id))
        except Exception as exc:
            record["error"] = f"{type(exc).__name__}: {exc}"
        observations.append(record)

    print("Capturing core graph digests after RO1 uploads...")
    core_after = {graph: client.named_graph_digest(graph) for graph in sorted(core_graphs)}
    changed_core_graphs = sorted(
        graph for graph in core_graphs if core_before.get(graph) != core_after.get(graph)
    )
    return {
        "observations": observations,
        "core_before": core_before,
        "core_after": core_after,
        "changed_core_graphs": changed_core_graphs,
        "counters": {
            "login_count": client.login_count,
            "token_refresh_count": client.token_refresh_count,
            "reauthentication_count": client.reauthentication_count,
            "failed_token_refresh_count": client.failed_token_refresh_count,
            "unexpected_401_count": client.unexpected_401_count,
            "load_count": client.load_count,
            "load_retry_count": client.load_retry_count,
        },
    }


def _aggregate(
    collected: dict[str, Any], all_cases: list[Any], seeds: list[int],
) -> tuple[dict[str, Any], str]:
    observations = collected["observations"]
    core_before, core_after = collected["core_before"], collected["core_after"]
    changed_core_graphs = collected["changed_core_graphs"]
    counters = collected["counters"]
    cases = observations
    passed = sum(1 for item in observations if item["pass"])
    completed_full = len(observations) == len(all_cases)
    metrics = {
        "registered_cases": len(all_cases),
        "executed_cases": len(cases),
        "passed_cases": passed,
        "roundtrip_pass_rate": passed / len(cases) if cases else 0.0,
        "graph_isomorphism_rate": (
            sum(1 for item in observations if item.get("graph", {}).get("isomorphic")) / len(cases)
            if cases
            else 0.0
        ),
        "api_precision_one_count": sum(
            1 for item in observations if item.get("api", {}).get("precision") == 1.0
        ),
        "api_recall_one_count": sum(
            1 for item in observations if item.get("api", {}).get("recall") == 1.0
        ),
        "registered_selection_recall_one_count": sum(
            1
            for item in observations
            if item.get("api", {}).get("registered_selection_recall") == 1.0
        ),
        "contained_case_count": sum(
            1 for item in observations if item.get("custom_graph_containment") is True
        ),
        "changed_core_graph_count": len(changed_core_graphs),
        "unrelated_class_failures": sum(
            1 for item in observations if item.get("unrelated_class_unchanged") is False
        ),
        "asserted_source_subset_failures": sum(
            1
            for item in observations
            if item.get("api", {}).get("asserted_source_is_baseline_subset") is False
        ),
        "api_login_count": counters["login_count"],
        "api_token_refresh_count": counters["token_refresh_count"],
        "api_reauthentication_count": counters["reauthentication_count"],
        "api_failed_token_refresh_count": counters["failed_token_refresh_count"],
        "api_unexpected_401_count": counters["unexpected_401_count"],
        "api_load_count": counters["load_count"],
        "api_load_retry_count": counters["load_retry_count"],
    }
    # An observed failure outranks an incomplete run: shortening the evidence
    # with --limit must not turn a real round-trip failure into "pending".
    observed_failure = bool(cases) and (
        passed != len(cases)
        or bool(changed_core_graphs)
        or metrics["unrelated_class_failures"] > 0
        or metrics["asserted_source_subset_failures"] > 0
    )
    all_pass = passed == len(cases) and not changed_core_graphs and bool(cases)
    verdict = (
        "not_supported"
        if observed_failure
        else "supported"
        if completed_full and all_pass
        else "pending"
    )
    write_evidence(
        OUTPUT_ROOT / "all_class_roundtrip.json",
        study_id="E-RO1",
        observations={
            "cases": observations,
            "core_graphs_before": core_before,
            "core_graphs_after": core_after,
            "changed_core_graphs": changed_core_graphs,
        },
        metrics=metrics,
        verdict_value=verdict,
        seeds=seeds,
        limitations=[
            "API expectations include source restrictions inherited through named superclass traversal.",
            "API expectations use the isolated GraphDB core closure because OWL 2 RL materialises restrictions absent from raw asserted-file traversal.",
            "The repository-wide inferred baseline is captured before any custom upload and combined with each registered generated selection.",
            "The evaluation uses the isolated validation GraphDB repository only.",
            "A --limit run reports 'pending' only when nothing failed; an observed failure is reported as not_supported regardless of how much of the population ran.",
        ],
    )
    return metrics, verdict




def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None)
    sharding.add_arguments(parser)
    args = parser.parse_args()
    result = execute(args.limit, seed_indexes=args.seed_indexes, shard_out=args.shard_out, merge_from=args.merge_from)
    if result is None:
        return 0
    metrics, verdict = result
    print(f"RO1 all-class round trip: {verdict}; {metrics['passed_cases']}/{metrics['executed_cases']}")
    return 0 if verdict in {"supported", "pending"} else 1


if __name__ == "__main__":
    from validation.common.run_log import run_logged

    try:
        raise SystemExit(run_logged("ro1_all_class_roundtrip", main))
    except (Ro1Error, FileNotFoundError) as error:
        print(f"RO1 round-trip evaluation failed: {error}", file=sys.stderr)
        raise SystemExit(2)
