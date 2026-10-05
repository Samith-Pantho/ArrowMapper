#!/usr/bin/env python3
"""Run RO3 metamorphic controls and finalise the aggregate verdict."""

from __future__ import annotations

import copy
import csv
import json
import sys
from pathlib import Path
from typing import Any, Mapping

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.evidence import write_evidence
from validation.common.ro1 import registered_seed_book
from validation.common.ro1_api import Ro1ApiClient
from validation.common.ro3 import ViolationTuple, response_tuples
from validation.clear_validation_graphs import clear_custom_graphs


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


def _finalise_metrics(_metamorphic_verdict: str, relation_violations: int) -> str:
    metrics_path = OUTPUT_ROOT / "metrics.json"
    payload = json.loads(metrics_path.read_text(encoding="utf-8"))
    metrics = dict(payload.get("metrics", {}))
    core = str(metrics.get("core_verdict", "pending"))

    ablation_rows = _load_csv(OUTPUT_ROOT / "ablation.csv") if (OUTPUT_ROOT / "ablation.csv").is_file() else []
    ablation_complete = sum(row.get("record_type") == "ablation" for row in ablation_rows) == 20
    shacl_rows = _load_csv(OUTPUT_ROOT / "shacl_agreement.csv") if (OUTPUT_ROOT / "shacl_agreement.csv").is_file() else []
    shacl_failures = sum(bool(row.get("failure")) for row in shacl_rows)
    shacl_unclassified = sum(
        row.get("tuple_agreement", "").lower() != "true" and not row.get("classification")
        for row in shacl_rows
    )
    iri_payload = json.loads((OUTPUT_ROOT / "iri_differential.json").read_text(encoding="utf-8")) if (OUTPUT_ROOT / "iri_differential.json").is_file() else {}
    iri_verdict = str(iri_payload.get("verdict", "pending"))
    supplements_complete = (
        ablation_complete and bool(shacl_rows) and shacl_failures == 0
        and shacl_unclassified == 0 and iri_verdict == "supported"
    )

    if core == "not_supported" or iri_verdict == "not_supported":
        verdict = "not_supported"
    elif core == "supported" and supplements_complete:
        verdict = "supported"
    elif core == "supported":
        verdict = "partially_supported"
    else:
        verdict = "pending"

    metrics.update({
        "ablation_complete": ablation_complete,
        "shacl_cases": len(shacl_rows),
        "shacl_engine_failures": shacl_failures,
        "shacl_unclassified_disagreements": shacl_unclassified,
        "iri_differential_verdict": iri_verdict,
        "metamorphic_relation_violations": relation_violations,
        "supplemental_complete": supplements_complete,
    })
    write_evidence(
        metrics_path, study_id="E-RO3", observations=payload.get("observations", {}),
        metrics=metrics, verdict_value=verdict,
        seeds=payload.get("provenance", {}).get("seeds", []),
        limitations=payload.get("limitations", []),
    )
    return verdict


def execute() -> tuple[dict[str, Any], str]:
    source = OUTPUT_ROOT / "observations.csv"
    if not source.is_file():
        raise RuntimeError("RO3 observations.csv is required before metamorphic controls")
    observations = _load_csv(source)
    faulty = [row for row in observations if row["tier"] == "single_fault" and row["neutral"].lower() == "false"]
    clean_by_condition = {
        condition: next((row for row in observations if row["tier"] == "clean" and row["condition"] == condition), None)
        for condition in {row["condition"] for row in observations}
    }
    samples = sorted(faulty, key=lambda row: row["case_id"])[:100]
    client = Ro1ApiClient.from_environment()
    client.login_fixture_user()
    admin = Ro1ApiClient.from_environment()
    admin.login_fixture_admin()
    results = []
    active_graph: tuple[str, str] | None = None

    for row in samples:
        graph_key = (row["seed"], row["condition"])
        if graph_key != active_graph:
            clear_custom_graphs(admin)
            graph_path = OUTPUT_ROOT / "artifacts" / "conditions" / f"{row['seed']}-{row['condition']}.ttl"
            admin.load_file(
                graph_path,
                named_graph=f"urn:arrowmapper:validation:ro3:{row['seed']}:{row['condition']}:metamorphic",
                source=f"RO3 metamorphic {row['seed']} {row['condition']}",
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

    violations = sum(not item["holds"] or int(item["http_status"]) >= 500 for item in results)
    complete = len(samples) == 100 and len(results) >= 200
    # These relations are registered diagnostics: a violation is retained as
    # a defect finding but does not itself change the RO3 claim verdict.
    verdict = "supported" if complete else "pending"
    metrics = {
        "sampled_documents": len(samples), "executions": len(results),
        "relation_violations": violations,
        "diagnostic_status": "violations_observed" if violations else "no_violations_observed",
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
    aggregate = _finalise_metrics(verdict, violations)
    return metrics, aggregate


def main() -> int:
    metrics, verdict = execute()
    print(f"RO3 metamorphic controls: {metrics['relation_violations']} violations; aggregate={verdict}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
