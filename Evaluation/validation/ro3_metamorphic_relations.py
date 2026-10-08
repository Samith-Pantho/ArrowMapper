#!/usr/bin/env python3
"""Run RO3 determinism and metamorphic controls over a stratified sample.

This is a diagnostic control: it writes ``metamorphic.json`` only. The RO3 claim
and objective verdicts follow from the evidence through ``claim_traceability.py``.
"""

from __future__ import annotations

import copy
import csv
import json
import os
import sys
from pathlib import Path
from typing import Any, Mapping

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from rdflib import Graph

from validation.common import sharding
from validation.common.run_log import event, track
from validation.common.evidence import write_evidence
from validation.common.graph_load import load_condition_graph
from validation.common.ro1 import registered_seed_book
from validation.common.ro1_api import Ro1ApiClient
from validation.common.ro3 import ViolationTuple, response_tuples, seed_set_complete
from validation.clear_validation_graphs import clear_custom_graphs


STUDY = "ro3_metamorphic_relations"
OUTPUT_ROOT = PACKAGE_ROOT / "outputs" / "ro3"


def _call(client: Ro1ApiClient, document: Mapping[str, Any]) -> tuple[int, set[ViolationTuple]]:
    response = client._api_request("POST", "/api/v1/validation/validate", json=document)
    return response.status_code, response_tuples(response.json()) if response.status_code == 200 else set()


def _remove_fault_target(document: dict[str, Any], incremental: set[ViolationTuple]) -> tuple[dict[str, Any], set[tuple[str, str]]]:
    result = copy.deepcopy(document)
    if not incremental:
        return result, set()
    target = sorted(incremental)[0]
    removed: set[tuple[str, str]] = set()
    if not target.row_id:
        result["sections"] = [section for section in result["sections"] if str(section.get("id")) != target.section_id]
        removed.add((target.section_id, ""))
        return result, removed
    for section in result["sections"]:
        if str(section.get("id")) != target.section_id:
            continue
        for plural in ("qualities", "activities"):
            before = len(section.get(plural, []))
            section[plural] = [row for row in section.get(plural, []) if str(row.get("id")) != target.row_id]
            if len(section[plural]) != before:
                removed.add((target.section_id, target.row_id))
    return result, removed


def _load_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def stratified_sample(rows: list[dict[str, str]], size: int) -> list[dict[str, str]]:
    """Take ``size`` rows evenly spaced through the rows ordered by seed, condition, then case.

    Evenly spaced picks cover every seed, condition, operator and document shape
    in proportion, where a prefix would draw from one corner of the design.
    """
    ordered = sorted(rows, key=lambda row: (row["seed"], row["condition"], row["case_id"]))
    if len(ordered) <= size:
        return ordered
    step = len(ordered) / size
    return [ordered[int(index * step)] for index in range(size)]


def execute(
    *, seed_indexes: str | None = None, shard_out: str | None = None, merge_from: str | None = None,
) -> tuple[dict[str, Any], str] | None:
    source = OUTPUT_ROOT / "observations.csv"
    if not source.is_file():
        raise RuntimeError("RO3 observations.csv is required before metamorphic controls")
    observations = _load_csv(source)
    faulty = [row for row in observations if row["tier"] == "single_fault" and row["neutral"].lower() == "false"]
    clean_by_condition = {
        condition: next((row for row in observations if row["tier"] == "clean" and row["condition"] == condition), None)
        for condition in {row["condition"] for row in observations}
    }
    samples = stratified_sample(faulty, 100)
    registered = registered_seed_book(PACKAGE_ROOT).for_group("ro3")
    mine = samples
    if seed_indexes is not None:
        keep = {str(seed) for _, seed in sharding.select(registered, seed_indexes)}
        mine = [row for row in samples if str(row["seed"]) in keep]
    load_count = load_retry_count = 0
    if merge_from:
        shards = sharding.read_shards(merge_from, STUDY)
        sharding.merged_seeds(shards)
        rank = {str(seed): position for position, seed in enumerate(registered)}
        entries = []
        for order, shard in enumerate(shards):
            for index, (seed, result) in enumerate(zip(shard["data"]["result_seeds"], shard["data"]["results"])):
                entries.append((rank[str(seed)], order, index, result))
        results = [result for *_, result in sorted(entries, key=lambda entry: entry[:3])]
        load_count = sum(shard["data"]["load_count"] for shard in shards)
        load_retry_count = sum(shard["data"]["load_retry_count"] for shard in shards)
        mine = samples
    else:
        client = Ro1ApiClient.from_environment()
        client.login_fixture_user()
        admin = Ro1ApiClient.from_environment()
        admin.login_fixture_admin()
        results = []
        active_graph: tuple[str, str] | None = None

        for row in track(mine, "metamorphic and determinism cases"):
            graph_key = (row["seed"], row["condition"])
            if graph_key != active_graph:
                clear_custom_graphs(admin)
                graph_path = OUTPUT_ROOT / "artifacts" / "conditions" / f"{row['seed']}-{row['condition']}.ttl"
                # Installed in bounded batches under the graph name the main study
                # used, so a difference between the two runs is the pipeline's and not
                # the install's. One request carrying the whole graph can outlast the
                # backend's request budget while the reasoner materialises it.
                condition_graph = Graph()
                condition_graph.parse(graph_path, format="turtle")
                load_condition_graph(
                    admin, condition_graph,
                    f"urn:arrowmapper:validation:ro3:{row['seed']}:{row['condition']}",
                    batch_size=int(os.environ.get("ARROWMAPPER_RO3_CONDITION_BATCH_SIZE", "500")),
                )
                active_graph = graph_key
            document = json.loads(row["document_json"])
            original = {ViolationTuple(**item) for item in json.loads(row["actual_tuples"])}

            status, resent_tuples = _call(client, document)
            results.append({
                "case_id": row["case_id"], "relation": "determinism_resend",
                "http_status": status, "holds": original == resent_tuples,
            })

            permuted = copy.deepcopy(document)
            permuted["sections"] = list(reversed(permuted.get("sections", [])))
            status, permuted_tuples = _call(client, permuted)
            results.append({
                "case_id": row["case_id"], "relation": "permute_sections",
                "http_status": status, "holds": original == permuted_tuples,
            })

            clean_row = clean_by_condition.get(row["condition"])
            if clean_row:
                extended = copy.deepcopy(document)
                clean_document = json.loads(clean_row["document_json"])
                extension = copy.deepcopy(clean_document["sections"][0])
                extension["id"] = f"{extension['id']}-metamorphic"
                for item in extension.get("qualities", []) + extension.get("activities", []):
                    item["id"] = f"{item['id']}-metamorphic"
                extended["sections"].append(extension)
                status, extended_tuples = _call(client, extended)
                existing_sections = {str(section["id"]) for section in document["sections"]}
                projected = {item for item in extended_tuples if item.section_id in existing_sections}
                results.append({
                    "case_id": row["case_id"], "relation": "add_clean_section",
                    "http_status": status, "holds": original == projected,
                })

            incremental = {ViolationTuple(**item) for item in json.loads(row["incremental_tuples"])}
            reduced, removed = _remove_fault_target(document, incremental)
            status, reduced_tuples = _call(client, reduced)
            expected_remaining = {
                item for item in original
                if (item.section_id, item.row_id) not in removed
                and not (item.section_id, "") in removed
            }
            results.append({
                "case_id": row["case_id"], "relation": "remove_faulty_row",
                "http_status": status, "holds": reduced_tuples == expected_remaining,
            })

        clear_custom_graphs(admin)
        load_count, load_retry_count = admin.load_count, admin.load_retry_count
        if shard_out:
            by_case = {row["case_id"]: row["seed"] for row in mine}
            sharding.write_shard(
                shard_out, STUDY,
                {"results": results, "result_seeds": [by_case[item["case_id"]] for item in results],
                 "load_count": load_count, "load_retry_count": load_retry_count},
                seeds=[int(seed) for seed in sorted({row["seed"] for row in mine})],
            )
            print(f"RO3 metamorphic shard written: {len(mine)} sampled documents, {len(results)} executions to {shard_out}")
            return None

    violations = sum(not item["holds"] or int(item["http_status"]) >= 500 for item in results)
    determinism_differences = sum(
        item["relation"] == "determinism_resend" and not item["holds"] for item in results
    )
    complete = len(samples) == 100 and len(results) >= 200 and seed_set_complete(OUTPUT_ROOT)
    # A relation violation is retained as a diagnostic finding. Two identical
    # requests answered differently is a defect in the checked behaviour, so it
    # keeps the evidence from being fully supported.
    verdict = "pending" if not complete else "partially_supported" if determinism_differences else "supported"
    metrics = {
        "sampled_documents": len(samples), "executions": len(results),
        "relation_violations": violations,
        "determinism_differences": determinism_differences,
        "sample_seeds": sorted({row["seed"] for row in samples}),
        "sample_conditions": sorted({row["condition"] for row in samples}),
        "sample_operators": len({row["operator"] for row in samples}),
        "sample_ten_section_documents": sum(row["document_shape"] == "10" for row in samples),
        "diagnostic_status": "violations_observed" if violations else "no_violations_observed",
        "api_load_count": load_count,
        "api_load_retry_count": load_retry_count,
        "by_relation": {
            relation: {
                "executions": sum(item["relation"] == relation for item in results),
                "violations": sum(item["relation"] == relation and not item["holds"] for item in results),
            }
            for relation in ("determinism_resend", "permute_sections", "add_clean_section", "remove_faulty_row")
        },
    }
    seeds = registered_seed_book(PACKAGE_ROOT).for_group("ro3")
    write_evidence(
        OUTPUT_ROOT / "metamorphic.json", study_id="E-RO3",
        observations={"relations": results}, metrics=metrics,
        verdict_value=verdict, seeds=seeds,
        limitations=["Metamorphic relations are diagnostic and do not replace the independent tuple oracle."],
    )
    return metrics, verdict


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    sharding.add_arguments(parser)
    args = parser.parse_args()
    result = execute(seed_indexes=args.seed_indexes, shard_out=args.shard_out, merge_from=args.merge_from)
    if result is None:
        return 0
    metrics, verdict = result
    print(
        f"RO3 metamorphic controls: {metrics['relation_violations']} violations, "
        f"{metrics['determinism_differences']} determinism differences"
    )
    # A determinism difference has to be traced to the harness or the pipeline
    # before any other RO3 result is read, so it fails the step loudly.
    return 1 if metrics["determinism_differences"] else 0


if __name__ == "__main__":
    from validation.common.run_log import run_logged

    raise SystemExit(run_logged("ro3_metamorphic_relations", main))
