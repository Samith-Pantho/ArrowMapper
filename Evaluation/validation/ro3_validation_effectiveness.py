#!/usr/bin/env python3
"""Run the registered RO3 clean-document and single-fault effectiveness study."""

from __future__ import annotations

import copy
import json
import math
import os
import re
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
REPO_ROOT = EVALUATION_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.clear_validation_graphs import clear_custom_graphs, custom_graphs
from validation.common.evidence import (
    sha256_file,
    runtime_metadata,
    write_csv_evidence,
    write_evidence,
    write_json_atomic,
    write_text_atomic,
)
from validation.common.metrics import wilson_interval
from validation.common.ro1 import build_registered_cases, load_population, parse_turtle, registered_seed_book
from validation.common.ro1_api import Ro1ApiClient
from validation.common.ro2 import entailed_units
from validation.common.ro3 import (
    CONDITIONS,
    LAYERS,
    SHAPE_MODEL,
    FaultOperator,
    ViolationTuple,
    apply_operator,
    cases_per_cell,
    clean_document,
    combined_condition_graph,
    field_layer_matrix,
    internal_iri,
    load_catalogue,
    operators,
    pairwise_covering_array,
    pairwise_coverage,
    response_availability,
    response_tuples,
    ten_section_document,
    valid_layer_combinations,
    write_graph,
)
from validation.common.ro3_oracle import OracleContext, evaluate_document


OUTPUT_ROOT = PACKAGE_ROOT / "outputs" / "ro3"
CATALOGUE_PATH = PACKAGE_ROOT / "config" / "ro3_fault_catalogue.yaml"
OBSERVATION_FIELDS = (
    "case_id", "tier", "seed", "condition", "operator", "row_type", "document_shape",
    "target_field", "manifest_sha256", "expected_tuples", "actual_tuples", "incremental_tuples",
    "missing_tuples", "unexpected_tuples", "expected_status", "actual_status", "status_correct",
    "detected", "neutral", "term_available", "applicability_available", "http_status",
    "elapsed_ms", "server_error", "document_json",
    "disagreement_classification",
)


def _tuple_json(values: Iterable[ViolationTuple]) -> str:
    return json.dumps([item.as_dict() for item in sorted(values)], sort_keys=True, separators=(",", ":"))


def _call(client: Ro1ApiClient, document: Mapping[str, Any]) -> tuple[int, dict[str, Any], str, float]:
    started = time.perf_counter()
    try:
        response = client._api_request("POST", "/api/v1/validation/validate", json=document)
        elapsed = (time.perf_counter() - started) * 1000.0
        try:
            payload = response.json()
        except ValueError:
            payload = {}
        error = "" if response.status_code < 500 else response.text[:500]
        return response.status_code, payload if isinstance(payload, dict) else {}, error, elapsed
    except Exception as exc:  # robustness is evidence, not an aborted denominator
        return 0, {}, f"{type(exc).__name__}: {exc}", (time.perf_counter() - started) * 1000.0


def _observe(
    *, client: Ro1ApiClient, document: dict[str, Any], context: OracleContext,
    case_id: str, tier: str, seed: int, condition: str, operator: str = "CLEAN",
    row_type: str = "", shape: int = 1, target_field: str = "",
    baseline: set[ViolationTuple] | None = None, manifest_sha256: str = "",
) -> dict[str, Any]:
    expected_result = evaluate_document(document, context)
    expected = expected_result["tuples"]
    incremental = expected - (baseline or set())
    status_code, response, server_error, elapsed = _call(client, document)
    actual = response_tuples(response)
    availability = response_availability(response)
    neutral = operator != "CLEAN" and not incremental
    detected = neutral or incremental.issubset(actual)
    missing = expected - actual
    unexpected = actual - expected
    disagreement_classification = ""
    if missing or unexpected:
        disagreement_classification = (
            "registered_boundary" if tier == "boundary" else "production_defect"
        )
    return {
        "case_id": case_id,
        "tier": tier,
        "seed": seed,
        "condition": condition,
        "operator": operator,
        "row_type": row_type,
        "document_shape": shape,
        "target_field": target_field,
        "manifest_sha256": manifest_sha256,
        "expected_tuples": _tuple_json(expected),
        "actual_tuples": _tuple_json(actual),
        "incremental_tuples": _tuple_json(incremental),
        "missing_tuples": _tuple_json(missing),
        "unexpected_tuples": _tuple_json(unexpected),
        "expected_status": expected_result["overall_status"],
        "actual_status": str(response.get("overall_status", "unavailable")),
        "status_correct": str(response.get("overall_status", "")) == expected_result["overall_status"],
        "detected": detected,
        "neutral": neutral,
        "term_available": availability["term_existence"],
        "applicability_available": availability["applicability"],
        "http_status": status_code,
        "elapsed_ms": round(elapsed, 3),
        "server_error": server_error,
        "document_json": json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False),
        "disagreement_classification": disagreement_classification,
    }


def _write_manifest(path: Path, rows: list[dict[str, Any]]) -> str:
    write_json_atomic(path, {"schema_version": 1, "cases": rows})
    digest = sha256_file(path)
    write_text_atomic(path.with_suffix(path.suffix + ".sha256"), f"{digest}  {path.name}\n")
    return digest


def _graphdb_unavailability_control(
    client: Ro1ApiClient, document: dict[str, Any]
) -> dict[str, Any]:
    suffix = os.environ.get("ARROWMAPPER_VALIDATION_NAME_SUFFIX", "")
    container = f"arrow_mapper_validation_test_graphdb{suffix}"
    if not re.fullmatch(r"arrow_mapper_validation_test_graphdb(?:_ro[1-5])?", container):
        raise RuntimeError(f"refusing unsafe GraphDB container target: {container}")
    stopped = False
    try:
        stop = subprocess.run(
            ["docker", "stop", container], capture_output=True, text=True, timeout=60, check=False
        )
        if stop.returncode != 0:
            return {"complete": False, "reason": stop.stderr.strip(), "container": container}
        stopped = True
        status_code, response, error, elapsed = _call(client, document)
        return {
            "complete": True,
            "container": container,
            "http_status": status_code,
            "overall_status": response.get("overall_status"),
            "term_status": response.get("term_existence", {}).get("status"),
            "applicability_status": response.get("applicability", {}).get("status"),
            "four_layers_present": all(layer in response for layer in LAYERS),
            "elapsed_ms": round(elapsed, 3),
            "error": error,
            "pass": (
                status_code == 200
                and response.get("overall_status") == "incomplete"
                and response.get("term_existence", {}).get("status") == "unavailable"
                and response.get("applicability", {}).get("status") == "unavailable"
            ),
        }
    finally:
        if stopped:
            started = subprocess.run(
                ["docker", "start", container], capture_output=True, text=True,
                timeout=60, check=False,
            )
            if started.returncode == 0:
                deadline = time.monotonic() + 180
                while time.monotonic() < deadline:
                    health = subprocess.run(
                        ["docker", "inspect", "--format", "{{.State.Health.Status}}", container],
                        capture_output=True, text=True, timeout=15, check=False,
                    )
                    if health.returncode == 0 and health.stdout.strip() == "healthy":
                        break
                    time.sleep(2)


def _cell_key(row: Mapping[str, Any]) -> tuple[str, str, int, str]:
    return str(row["operator"]), str(row["row_type"]), int(row["document_shape"]), str(row["condition"])


def _positive_control(document: dict[str, Any], control: str, row_type: str) -> dict[str, Any]:
    result = copy.deepcopy(document)
    section = result["sections"][0]
    rows = section["qualities" if row_type == "quality" else "activities"]
    row = rows[0]
    lexical = {
        "PC-NONASCII": "https://company.example.test/mått",
        "PC-IPRIVATE-QUERY": "https://company.example.test/value?q=\ue000",
        "PC-EMPTY-AUTH": "file:///company/value",
        "PC-URN": "urn:company:value",
        "PC-IPV6": "https://[2001:db8::1]/value",
        "PC-PCT": "https://company.example.test/a%20b",
        "PC-UPPER-SCHEME": "HTTPS://company.example.test/value",
    }
    if control in lexical:
        row["internalUri"] = lexical[control]
    elif control == "PC-SENTINEL":
        row["uom"] = "-"
    elif control == "PC-HTTPS":
        row["pcaUri"] = str(row["pcaUri"]).replace("http://", "https://", 1)
    elif control == "PC-SLASH":
        row["pcaUri"] = str(row["pcaUri"]).rstrip("/") + "/"
    elif control == "PC-DUPLICATE":
        duplicate = copy.deepcopy(row)
        duplicate["id"] = f"{duplicate['id']}-duplicate"
        rows.append(duplicate)
    return result


def _blind_spot(document: dict[str, Any], blind_spot: str, population, source_oracle) -> dict[str, Any]:
    result = copy.deepcopy(document)
    section = result["sections"][0]
    quality = section["qualities"][0]
    if blind_spot == "SEM-SWAP":
        rows = section["qualities"]
        if len(rows) == 1:
            duplicate = copy.deepcopy(rows[0])
            duplicate["id"] = f"{duplicate['id']}-swap"
            duplicate["pcaUri"] = population.qualities[1].uri
            duplicate["pcaName"] = population.qualities[1].label
            duplicate["internalUri"] = rows[0]["internalUri"]
            rows.append(duplicate)
        rows[0]["internalUri"], rows[1]["internalUri"] = rows[1]["internalUri"], rows[0]["internalUri"]
    elif blind_spot == "SEM-UNIT":
        alternatives = sorted({
            unit.uri
            for term in population.qualities
            if term.uri != quality["pcaUri"]
            for unit in entailed_units(source_oracle, term.uri)
            if unit.uri and unit.uri != quality.get("uom")
        })
        if not alternatives:
            raise RuntimeError("SEM-UNIT could not find an existing incompatible unit candidate")
        quality["uom"] = alternatives[0]
    elif blind_spot == "SEM-DTYPE":
        quality["dataType"] = "definitely-not-a-data-type"
    elif blind_spot == "SEM-NAME":
        quality["internalName"] = "Contradictory company label"
    return result


def _boundary_control(document: dict[str, Any], boundary: str) -> dict[str, Any]:
    result = copy.deepcopy(document)
    if boundary == "MALFORMED-CLASS":
        result["sections"][0]["pcaClass"]["pcaUri"] = "not a legal class IRI"
    elif boundary == "NO-CLASS":
        result["sections"][0]["pcaClass"] = None
    elif boundary == "EMPTY-SECTIONS":
        result["sections"] = []
    elif boundary == "EMPTY-REQUEST":
        result = {}
    return result


def calculate_metrics(rows: list[dict[str, Any]], catalogue: Mapping[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]], str]:
    threshold = float(catalogue["acceptance"]["minimum_detection_rate_per_cell"])
    required_count = int(catalogue["sampling"]["cases_per_cell"])
    grouped: dict[tuple[str, str, int, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        if row["tier"] == "single_fault":
            grouped[_cell_key(row)].append(row)

    coverage_rows: list[dict[str, Any]] = []
    cell_passes = []
    cell_rate_passes = []
    cell_size_passes = []
    for key, members in sorted(grouped.items()):
        eligible = [row for row in members if not row["neutral"]]
        detected = sum(bool(row["detected"]) for row in eligible)
        rate = detected / len(eligible) if eligible else None
        low, high = wilson_interval(detected, len(eligible)) if eligible else (0.0, 1.0)
        class_ids = {
            json.loads(row["document_json"])["sections"][0]["pcaClass"]["pcaUri"]
            for row in members
        }
        enough = len(members) >= required_count
        rate_passes = rate is None or rate >= threshold
        passes = enough and rate_passes
        cell_passes.append(passes)
        cell_rate_passes.append(rate_passes)
        cell_size_passes.append(enough)
        coverage_rows.append({
            "tier": "A", "operator": key[0], "row_type": key[1], "document_shape": key[2],
            "condition": key[3], "planned_cases": required_count, "executed_cases": len(members),
            "eligible_cases": len(eligible), "neutral_cases": len(members) - len(eligible),
            "detected_cases": detected, "detection_rate": "" if rate is None else rate,
            "wilson_low": low, "wilson_high": high, "class_coverage": len(class_ids),
            "criterion_met": passes,
        })

    tier_b_required = len(valid_layer_combinations(catalogue))
    tier_c_array = pairwise_covering_array(SHAPE_MODEL)
    tier_c_pair_coverage = pairwise_coverage(tier_c_array, SHAPE_MODEL)
    interaction_complete = True
    for condition in CONDITIONS:
        for tier, required in (("B", tier_b_required), ("C", len(tier_c_array))):
            executed = sum(row["tier"] == f"tier_{tier.lower()}" and row["condition"] == condition for row in rows)
            complete = executed == required
            interaction_complete = interaction_complete and complete
            coverage_rows.append({
                "tier": tier, "operator": "ALL", "row_type": "mixed", "document_shape": "mixed",
                "condition": condition, "planned_cases": required, "executed_cases": executed,
                "eligible_cases": executed, "neutral_cases": 0,
                "detected_cases": sum(
                    bool(row["detected"]) for row in rows
                    if row["tier"] == f"tier_{tier.lower()}" and row["condition"] == condition
                ),
                "detection_rate": "", "wilson_low": "", "wilson_high": "", "class_coverage": "",
                "criterion_met": complete,
            })

    clean_by_condition: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        if row["tier"] == "clean":
            clean_by_condition[str(row["condition"])].append(row)
    clean_metrics = {}
    false_positive_passes = []
    false_positive_rate_passes = []
    clean_complete = []
    for condition in CONDITIONS:
        members = clean_by_condition[condition]
        false_positives = sum(row["unexpected_tuples"] != "[]" for row in members)
        rate = false_positives / len(members) if members else 1.0
        low, high = wilson_interval(false_positives, len(members)) if members else (0.0, 1.0)
        rate_passes = rate <= float(catalogue["acceptance"]["maximum_clean_false_positive_rate"])
        passes = bool(members) and rate_passes
        false_positive_passes.append(passes)
        false_positive_rate_passes.append(rate_passes)
        clean_complete.append(bool(members))
        actual_statuses = {
            status: sum(row["actual_status"] == status for row in members)
            for status in ("pass", "warning", "error", "incomplete", "unavailable")
        }
        clean_metrics[condition] = {
            "documents": len(members), "false_positive_documents": false_positives,
            "false_positive_rate": rate, "wilson_95": [low, high],
            "expected_statuses": dict(sorted({status: sum(row["expected_status"] == status for row in members) for status in ("pass", "warning", "error", "incomplete")}.items())),
            "actual_statuses": actual_statuses,
            "criterion_met": passes,
        }

    eligible = [row for row in rows if row["tier"] == "single_fault" and not row["neutral"]]
    expected_items = [item for row in eligible for item in json.loads(row["incremental_tuples"])]
    detected_items = []
    actual_sets = {row["case_id"]: {tuple(sorted(item.items())) for item in json.loads(row["actual_tuples"])} for row in eligible}
    for row in eligible:
        for item in json.loads(row["incremental_tuples"]):
            if tuple(sorted(item.items())) in actual_sets[row["case_id"]]:
                detected_items.append(item)
    severity_correct = sum(item in detected_items for item in expected_items)
    localisation_total = len(detected_items)
    severity_accuracy = severity_correct / len(expected_items) if expected_items else 1.0
    scored_rows = [row for row in rows if row["tier"] in {"clean", "single_fault", "tier_b", "tier_c"}]
    status_accuracy = sum(bool(row["status_correct"]) for row in scored_rows) / len(scored_rows) if scored_rows else 0.0
    status_confusion = {
        expected: {
            actual: sum(
                row["expected_status"] == expected and row["actual_status"] == actual
                for row in scored_rows
            )
            for actual in ("pass", "warning", "error", "incomplete", "unavailable")
        }
        for expected in ("pass", "warning", "error", "incomplete")
    }
    http_5xx = sum(int(row["http_status"]) >= 500 for row in rows)
    request_failures = sum(int(row["http_status"]) == 0 for row in rows)
    timeouts = sum("timeout" in str(row["server_error"]).lower() for row in rows)
    server_errors = sum(bool(row["server_error"]) or int(row["http_status"]) >= 500 for row in rows)
    unclassified_disagreements = sum(
        (row["missing_tuples"] != "[]" or row["unexpected_tuples"] != "[]")
        and not row["disagreement_classification"]
        for row in rows
    )
    silent_by_control = {
        str(item["id"]): set(item["silent_layers"])
        for item in catalogue.get("positive_controls", [])
    }
    positive_rows = [row for row in rows if row["tier"] == "positive_control"]
    positive_failures = 0
    for row in positive_rows:
        unexpected = {item["layer"] for item in json.loads(row["unexpected_tuples"])}
        positive_failures += bool(unexpected & silent_by_control.get(str(row["operator"]), set()))
    blind_rows = [row for row in rows if row["tier"] == "blind_spot"]
    blind_silent = sum(row["unexpected_tuples"] == "[]" for row in blind_rows)
    mixed_rows = [row for row in rows if row["tier"] == "availability_control"]
    mixed_availability_failures = sum(
        not bool(row["term_available"]) or not bool(row["applicability_available"])
        or int(row["http_status"]) != 200
        for row in mixed_rows
    )

    violation_precision: dict[str, dict[str, Any]] = {}
    for condition in CONDITIONS:
        violation_precision[condition] = {}
        condition_rows = [row for row in rows if row["condition"] == condition]
        for layer in LAYERS:
            expected_count = reported_count = matched_count = 0
            for row in condition_rows:
                expected = {
                    tuple(sorted(item.items())) for item in json.loads(row["expected_tuples"])
                    if item["layer"] == layer
                }
                actual = {
                    tuple(sorted(item.items())) for item in json.loads(row["actual_tuples"])
                    if item["layer"] == layer
                }
                expected_count += len(expected)
                reported_count += len(actual)
                matched_count += len(expected & actual)
            violation_precision[condition][layer] = {
                "expected": expected_count,
                "reported": reported_count,
                "matched": matched_count,
                "unexpected": reported_count - matched_count,
                "precision": matched_count / reported_count if reported_count else 1.0,
            }

    save_decisions: dict[str, dict[str, Any]] = {}
    for condition in CONDITIONS:
        condition_rows = [
            row for row in rows
            if row["condition"] == condition and row["tier"] in {"clean", "single_fault"}
        ]
        save_decisions[condition] = {}
        for group, members in (
            ("clean", [row for row in condition_rows if row["tier"] == "clean"]),
            ("faulty", [row for row in condition_rows if row["tier"] == "single_fault"]),
        ):
            expected_accept = [row["expected_status"] in {"pass", "warning"} for row in members]
            actual_accept = [row["actual_status"] in {"pass", "warning"} for row in members]
            save_decisions[condition][group] = {
                "documents": len(members),
                "accepted_should_reject": sum(
                    actual and not expected for actual, expected in zip(actual_accept, expected_accept)
                ),
                "rejected_should_accept": sum(
                    not actual and expected for actual, expected in zip(actual_accept, expected_accept)
                ),
                "expected_accepted": sum(expected_accept),
                "actual_accepted": sum(actual_accept),
            }
    per_operator = {}
    detection_signatures: dict[tuple[str, ...], list[str]] = defaultdict(list)
    for operator in sorted({row["operator"] for row in eligible}):
        members = [row for row in eligible if row["operator"] == operator]
        detected = sum(bool(row["detected"]) for row in members)
        layers = tuple(sorted({
            item["layer"] for row in members for item in json.loads(row["actual_tuples"])
            if item in json.loads(row["incremental_tuples"])
        }))
        per_operator[operator] = {
            "eligible": len(members), "detected": detected,
            "rate": detected / len(members) if members else None,
            "detection_layers": list(layers),
        }
        detection_signatures[layers].append(operator)
    macro_detection = (
        sum(item["rate"] for item in per_operator.values() if item["rate"] is not None)
        / len(per_operator) if per_operator else None
    )
    merged_rates = []
    for signature, operator_ids in detection_signatures.items():
        rates = [per_operator[operator_id]["rate"] for operator_id in operator_ids]
        merged_rates.append(sum(rates) / len(rates))
    coupling_misses = []
    for row in rows:
        if row["tier"] != "tier_b" or bool(row["detected"]):
            continue
        constituents = [value for value in str(row["operator"]).split("+") if value]
        if constituents and all(per_operator.get(value, {}).get("rate") == 1.0 for value in constituents):
            coupling_misses.append(row["case_id"])
    raw_tier_b = math.prod(
        1 + sum(operator.layer == layer for operator in operators(catalogue)) for layer in LAYERS
    ) - 1
    observed_core_failure = (
        (bool(cell_rate_passes) and not all(cell_rate_passes))
        or not all(false_positive_rate_passes)
        or severity_accuracy != 1.0 or status_accuracy != 1.0 or server_errors != 0
        or positive_failures != 0 or mixed_availability_failures != 0
    )
    core_supported = (
        bool(cell_passes) and all(cell_passes) and all(false_positive_passes)
        and severity_accuracy == 1.0 and status_accuracy == 1.0 and server_errors == 0
        and interaction_complete
        and positive_failures == 0
        and mixed_availability_failures == 0
        and unclassified_disagreements == 0
    )
    shortened = cases_per_cell(catalogue) < required_count
    core_verdict = (
        "not_supported" if observed_core_failure
        else "supported" if core_supported
        else "pending"
    )
    metrics = {
        "registered_cases_per_cell": required_count,
        "executed_cases_per_cell": cases_per_cell(catalogue),
        "detection_cells": len(grouped),
        "cells_meeting_detection_and_size_criteria": sum(cell_passes),
        "all_detection_cells_met": bool(cell_passes) and all(cell_passes),
        "clean_documents": clean_metrics,
        "severity_accuracy": severity_accuracy,
        "row_localisation_accuracy": severity_accuracy,
        "field_localisation_accuracy": severity_accuracy,
        "detected_expected_violation_count": len(detected_items),
        "expected_violation_count": len(expected_items),
        "overall_status_accuracy": status_accuracy,
        "overall_status_confusion_matrix": status_confusion,
        "save_decision_outcomes": save_decisions,
        "violation_level_precision": violation_precision,
        "server_errors_and_timeouts": server_errors,
        "http_5xx": http_5xx,
        "request_failures": request_failures,
        "timeouts": timeouts,
        "unclassified_oracle_disagreements": unclassified_disagreements,
        "positive_control_cases": len(positive_rows),
        "positive_control_failures": positive_failures,
        "mixed_iri_availability_cases": len(mixed_rows),
        "mixed_iri_availability_failures": mixed_availability_failures,
        "blind_spot_cases": len(blind_rows),
        "blind_spot_silence_rate": blind_silent / len(blind_rows) if blind_rows else None,
        "boundary_cases": sum(row["tier"] == "boundary" for row in rows),
        "neutral_cases": sum(bool(row["neutral"]) for row in rows),
        "per_operator_detection": per_operator,
        "macro_detection_rate": macro_detection,
        "merged_detection_rate": sum(merged_rates) / len(merged_rates) if merged_rates else None,
        "merged_detection_groups": [
            {"layers": list(signature), "operators": operator_ids}
            for signature, operator_ids in sorted(detection_signatures.items())
        ],
        "coupling_misses": coupling_misses,
        "field_by_layer": field_layer_matrix(),
        "tier_b_valid_combinations": len(valid_layer_combinations(catalogue)),
        "tier_b_raw_combinations": raw_tier_b,
        "tier_b_constraint_exclusions": raw_tier_b - len(valid_layer_combinations(catalogue)),
        "tier_b_complete": interaction_complete,
        "tier_c_rows": len(tier_c_array),
        "tier_c_pairwise_coverage": tier_c_pair_coverage,
        "core_verdict": core_verdict,
        "shortened_run": shortened,
        "cell_size_complete": bool(cell_size_passes) and all(cell_size_passes),
        "clean_tier_complete": all(clean_complete),
        "supplemental_complete": False,
    }
    return metrics, coverage_rows, core_verdict


def execute() -> tuple[dict[str, Any], str]:
    catalogue = load_catalogue(CATALOGUE_PATH)
    preregistration = json.loads(
        (PACKAGE_ROOT / "config" / "preregistration.yaml").read_text(encoding="utf-8")
    )
    registration = next(item for item in preregistration["studies"] if item["id"] == "E-RO3")
    catalogue_input = next(
        item for item in registration["inputs"]
        if item["path"].endswith("config/ro3_fault_catalogue.yaml")
    )
    actual_catalogue_hash = sha256_file(CATALOGUE_PATH)
    if actual_catalogue_hash != str(catalogue_input["sha256"]).lower():
        raise RuntimeError(
            "RO3 fault catalogue changed after preregistration: "
            f"expected {catalogue_input['sha256']}, received {actual_catalogue_hash}"
        )
    seed_book = registered_seed_book(PACKAGE_ROOT)
    seeds = seed_book.for_group("ro3")
    population, source_oracle = load_population(REPO_ROOT)
    population.assert_registered_counts()
    all_cases = build_registered_cases(population, seeds)
    cases_by_seed = {seed: [case for case in all_cases if case.seed == seed] for seed in seeds}

    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    materialised_catalogue = {
        **catalogue,
        "study_id": "E-RO3",
        "verdict": "supported",
        "metrics": {
            "operator_count": len(catalogue["operators"]),
            "condition_count": len(CONDITIONS),
        },
        "limitations": ["The catalogue models generated faults, not field prevalence."],
        "provenance": runtime_metadata(seeds),
    }
    catalogue_output = write_json_atomic(OUTPUT_ROOT / "fault_catalogue.json", materialised_catalogue)
    write_text_atomic(
        catalogue_output.with_suffix(catalogue_output.suffix + ".sha256"),
        f"{sha256_file(catalogue_output)}  {catalogue_output.name}\n",
    )

    admin = Ro1ApiClient.from_environment()
    user = Ro1ApiClient.from_environment()
    admin.login_fixture_admin()
    user.login_fixture_user()
    present = custom_graphs(admin)
    if present:
        raise RuntimeError(f"RO3 requires an empty custom-graph boundary; found {present}")

    observations: list[dict[str, Any]] = []
    registered_ops = operators(catalogue)
    operators_by_id = {operator.id: operator for operator in registered_ops}
    per_cell = cases_per_cell(catalogue)
    per_seed = max(1, per_cell // len(seeds))
    processed = 0
    oracle_sensitivity_checks = 0
    oracle_sensitivity_failures = 0

    for seed_index, seed in enumerate(seeds):
        seed_cases = cases_by_seed[seed]
        generation = admin.generate(
            name=f"ro3-template-{seed}",
            mapped_classes=[case.as_api_mapping() for case in seed_cases],
        )
        turtle, _ = admin.download(str(generation["file_id"]))
        generated_graph = parse_turtle(turtle)

        for condition in CONDITIONS:
            clear_custom_graphs(admin)
            condition_graph = combined_condition_graph(seed_cases, condition, seed)
            # Use the actual generated template as the installed half. The
            # deterministic graph builder contributes company triples (and
            # duplicate template triples, harmless under RDF set semantics).
            for triple in generated_graph:
                condition_graph.add(triple)
            graph_path = OUTPUT_ROOT / "artifacts" / "conditions" / f"{seed}-{condition}.ttl"
            write_graph(graph_path, condition_graph)
            graph_name = f"urn:arrowmapper:validation:ro3:{seed}:{condition}"
            admin.load_file(graph_path, named_graph=graph_name, source=f"RO3 {seed} {condition}")
            context = OracleContext.from_graphs(source_oracle.graph, condition_graph)
            wrong_condition = "C1" if condition == "C0" else "C0"
            wrong_context = OracleContext.from_graphs(
                source_oracle.graph,
                combined_condition_graph(seed_cases, wrong_condition, seed),
            )
            oracle_sensitivity_checks += 1
            sensitivity_detected = any(
                evaluate_document(clean_document(case, source_oracle), context)["tuples"]
                != evaluate_document(clean_document(case, source_oracle), wrong_context)["tuples"]
                for case in seed_cases
            )
            oracle_sensitivity_failures += not sensitivity_detected

            manifest_rows: list[dict[str, Any]] = []
            scheduled: list[tuple[str, str, FaultOperator | None, str, int, dict[str, Any], set[ViolationTuple], str]] = []
            for case_index, case in enumerate(seed_cases):
                document = clean_document(case, source_oracle, case_index=case_index)
                scheduled.append((f"clean-{seed}-{condition}-{case_index:03d}", "clean", None, "", 1, document, set(), ""))

            for op_index, operator in enumerate(registered_ops):
                for row_type in operator.rows:
                    for shape in (1, 10):
                        for local_index in range(per_seed):
                            class_index = (op_index * 37 + local_index * 5 + seed_index) % len(seed_cases)
                            case = seed_cases[class_index]
                            clean = clean_document(case, source_oracle, case_index=local_index)
                            baseline = evaluate_document(clean, context)["tuples"]
                            mutated, target = apply_operator(
                                clean, operator, row_type, population=population,
                                case_index=seed_index * per_seed + local_index,
                            )
                            if shape == 10:
                                context_docs = [
                                    clean_document(seed_cases[(class_index + offset) % len(seed_cases)], source_oracle, case_index=100 + offset)
                                    for offset in range(1, 10)
                                ]
                                mutated = ten_section_document(mutated, context_docs)
                                baseline = evaluate_document(
                                    ten_section_document(clean, context_docs), context
                                )["tuples"]
                            case_id = f"fault-{seed}-{condition}-{operator.id}-{row_type}-s{shape}-{local_index:02d}"
                            scheduled.append((case_id, "single_fault", operator, row_type, shape, mutated, baseline, target["field"]))

            # Tier B: exhaustive valid combinations of one operator (or none)
            # per layer. The valid combination set comes from an independent
            # enumerator in common.ro3.
            if seed_index == 0:
                for combo_index, combination in enumerate(valid_layer_combinations(catalogue)):
                    case = seed_cases[(combo_index * 5) % len(seed_cases)]
                    clean = clean_document(case, source_oracle, case_index=20000 + combo_index)
                    baseline = evaluate_document(clean, context)["tuples"]
                    mutated = clean
                    selected_ids = [value for value in combination if value != "NONE"]
                    for offset, operator_id in enumerate(selected_ids):
                        selected = operators_by_id[operator_id]
                        row_type = "quality" if "quality" in selected.rows else (
                            "activity" if "activity" in selected.rows else "section"
                        )
                        mutated, _ = apply_operator(
                            mutated, selected, row_type, population=population,
                            case_index=combo_index + offset, target_field=selected.fields[0],
                        )
                    synthetic = FaultOperator(
                        id="+".join(selected_ids), layer="interaction", rows=("mixed",),
                        fields=("mixed",), severity="error", mutation="pre_applied",
                    )
                    scheduled.append((
                        f"tier-b-{condition}-{combo_index:04d}", "tier_b", synthetic,
                        "mixed", 1, mutated, baseline, "mixed",
                    ))

                # Tier C: pairwise coverage over document-shape parameters.
                pairwise_rows = pairwise_covering_array(SHAPE_MODEL)
                ranked = sorted(seed_cases, key=lambda item: len(item.qualities) + len(item.activities))
                bands = {
                    "small": ranked[: len(ranked) // 3],
                    "medium": ranked[len(ranked) // 3 : 2 * len(ranked) // 3],
                    "large": ranked[2 * len(ranked) // 3 :],
                }
                for array_index, parameters in enumerate(pairwise_rows):
                    band = bands[parameters["class_stratum"]]
                    case = band[array_index % len(band)]
                    clean = clean_document(case, source_oracle, case_index=30000 + array_index)
                    plural = "qualities" if parameters["row_type"] == "quality" else "activities"
                    rows_for_type = clean["sections"][0][plural]
                    while len(rows_for_type) < 3:
                        clone = copy.deepcopy(rows_for_type[-1])
                        clone["id"] = f"{clone['id']}-pair{len(rows_for_type)}"
                        rows_for_type.append(clone)
                    position = {"first": 0, "middle": 1, "last": 2}[parameters["row_position"]]
                    candidates = [op for op in registered_ops if parameters["row_type"] in op.rows]
                    desired = parameters["target_field"]
                    matching = [op for op in candidates if desired in op.fields]
                    selected = (matching or candidates)[array_index % len(matching or candidates)]
                    mutated, target = apply_operator(
                        clean, selected, parameters["row_type"], population=population,
                        case_index=array_index, row_index=position,
                        target_field=None if desired == "other" else desired,
                    )
                    baseline_document = clean
                    if parameters["document_shape"] == "10":
                        context_docs = [
                            clean_document(seed_cases[(array_index + offset) % len(seed_cases)], source_oracle, case_index=40000 + offset)
                            for offset in range(1, 10)
                        ]
                        mutated = ten_section_document(mutated, context_docs)
                        baseline_document = ten_section_document(clean, context_docs)
                    baseline = evaluate_document(baseline_document, context)["tuples"]
                    synthetic = FaultOperator(
                        id=f"PAIR:{selected.id}", layer=selected.layer, rows=selected.rows,
                        fields=selected.fields, severity=selected.severity, mutation="pre_applied",
                    )
                    scheduled.append((
                        f"tier-c-{condition}-{array_index:04d}", "tier_c", synthetic,
                        parameters["row_type"], int(parameters["document_shape"]), mutated,
                        baseline, target["field"],
                    ))

                # Positive controls guard against indiscriminate rejection.
                base_case = next(
                    case for case in seed_cases
                    if len(case.qualities) >= 2
                    and len({
                        (
                            context.mentioned(internal_iri(term.uri, "quality")),
                            context.applicable(
                                case.class_uri,
                                internal_iri(term.uri, "quality"),
                                "quality",
                            ),
                        )
                        for term in case.qualities[:2]
                    }) == 1
                )
                base_document = clean_document(base_case, source_oracle, case_index=50000)
                base_expected = evaluate_document(base_document, context)["tuples"]
                for control in catalogue.get("positive_controls", []):
                    control_id = str(control["id"])
                    row_types = ("quality",) if control_id == "PC-SENTINEL" else ("quality", "activity")
                    if control_id == "PC-INHERITED":
                        # The clean all-class template already exercises named
                        # superclass entailment wherever the source hierarchy
                        # supplies it; retain one diagnostic row here.
                        row_types = ("quality",)
                    for row_type in row_types:
                        mutated = _positive_control(base_document, control_id, row_type)
                        if control_id == "PC-INHERITED":
                            by_class = {case.class_uri: case for case in seed_cases}
                            inherited = None
                            for child in seed_cases:
                                for parent_uri in source_oracle.transitive_superclasses(child.class_uri):
                                    parent = by_class.get(parent_uri)
                                    if parent_uri != child.class_uri and parent and parent.qualities:
                                        inherited = (child, parent.qualities[0])
                                        break
                                if inherited:
                                    break
                            if inherited:
                                child, inherited_quality = inherited
                                mutated = clean_document(child, source_oracle, case_index=50001)
                                row = mutated["sections"][0]["qualities"][0]
                                row["pcaName"] = inherited_quality.label
                                row["pcaUri"] = inherited_quality.uri
                            else:
                                raise RuntimeError("PC-INHERITED could not find a mapped named superclass")
                        synthetic = FaultOperator(
                            id=control_id, layer="control", rows=(row_type,), fields=("",),
                            severity="warning", mutation="pre_applied",
                        )
                        scheduled.append((
                            f"positive-{condition}-{control_id}-{row_type}", "positive_control",
                            synthetic, row_type, 1, mutated, base_expected, "",
                        ))
                        if control_id == "PC-SENTINEL":
                            empty_sentinel = copy.deepcopy(mutated)
                            empty_sentinel["sections"][0]["qualities"][0]["uom"] = ""
                            scheduled.append((
                                f"positive-{condition}-{control_id}-{row_type}-empty",
                                "positive_control", synthetic, row_type, 1,
                                empty_sentinel, base_expected, "uom",
                            ))

                for blind_spot in catalogue.get("blind_spots", []):
                    mutated = _blind_spot(
                        base_document, str(blind_spot), population, source_oracle
                    )
                    synthetic = FaultOperator(
                        id=str(blind_spot), layer="blind_spot", rows=("quality",), fields=("",),
                        severity="warning", mutation="pre_applied",
                    )
                    scheduled.append((
                        f"blind-{condition}-{blind_spot}", "blind_spot", synthetic,
                        "quality", 1, mutated, base_expected, "",
                    ))

                for boundary in catalogue.get("boundary_controls", []):
                    mutated = _boundary_control(base_document, str(boundary))
                    synthetic = FaultOperator(
                        id=str(boundary), layer="boundary", rows=("section",), fields=("pcaUri",),
                        severity="error", mutation="pre_applied",
                    )
                    scheduled.append((
                        f"boundary-{condition}-{boundary}", "boundary", synthetic,
                        "section", 1, mutated, base_expected, "pcaUri",
                    ))

                # Fact 3's guard control: malformed values must be filtered
                # without making either graph-backed layer unavailable for the
                # well-formed rows that share the same request.
                mixed = copy.deepcopy(base_document)
                malformed = copy.deepcopy(mixed["sections"][0]["qualities"][0])
                malformed["id"] = f"{malformed['id']}-malformed-peer"
                malformed["internalUri"] = "relative/no-scheme"
                mixed["sections"][0]["qualities"].append(malformed)
                mixed_control = FaultOperator(
                    id="CTRL-MIXED-IRI", layer="control", rows=("quality",),
                    fields=("internalUri",), severity="error", mutation="pre_applied",
                )
                scheduled.append((
                    f"availability-{condition}-mixed-iri", "availability_control",
                    mixed_control, "quality", 1, mixed, base_expected, "internalUri",
                ))

            for case_id, tier, operator, row_type, shape, document, baseline, target_field in scheduled:
                expected = evaluate_document(document, context)
                manifest_rows.append({
                    "case_id": case_id, "tier": tier, "condition": condition,
                    "operator": operator.id if operator else "CLEAN", "row_type": row_type,
                    "document_shape": shape, "target_field": target_field,
                    "expected_status": expected["overall_status"],
                    "expected_tuples": [item.as_dict() for item in sorted(expected["tuples"])],
                    "document": document,
                })
            manifest_path = OUTPUT_ROOT / "artifacts" / "manifests" / f"{seed}-{condition}.json"
            manifest_digest = _write_manifest(manifest_path, manifest_rows)

            for case_id, tier, operator, row_type, shape, document, baseline, target_field in scheduled:
                observations.append(_observe(
                    client=user, document=document, context=context, case_id=case_id, tier=tier,
                    seed=seed, condition=condition, operator=operator.id if operator else "CLEAN",
                    row_type=row_type, shape=shape, target_field=target_field,
                    baseline=baseline, manifest_sha256=manifest_digest,
                ))
                processed += 1
                if processed % 500 == 0:
                    print(f"RO3: {processed} validation cases completed", flush=True)
            clear_custom_graphs(admin)

    availability_document = clean_document(cases_by_seed[seeds[0]][0], source_oracle, case_index=60000)
    availability_control = _graphdb_unavailability_control(user, availability_document)

    write_csv_evidence(OUTPUT_ROOT / "observations.csv", OBSERVATION_FIELDS, observations)
    metrics, coverage_rows, core_verdict = calculate_metrics(observations, catalogue)
    source_context = OracleContext.from_graphs(source_oracle.graph)
    registered_iris = {
        term.uri
        for terms in (population.equipment_classes, population.qualities, population.activities)
        for term in terms
    }
    mention_only = sorted(
        iri for iri in registered_iris
        if source_context.mentioned(iri) and not source_context.declared(iri)
    )
    metrics["registered_iri_count"] = len(registered_iris)
    metrics["mention_only_iri_count"] = len(mention_only)
    metrics["mention_only_iris"] = mention_only
    metrics["graphdb_ruleset"] = "owl2-rl"
    metrics["wrong_condition_oracle_checks"] = oracle_sensitivity_checks
    metrics["wrong_condition_oracle_failures"] = oracle_sensitivity_failures
    metrics["graphdb_unavailability_control"] = availability_control
    if oracle_sensitivity_failures:
        core_verdict = "not_supported"
        metrics["core_verdict"] = core_verdict
    if availability_control.get("complete") and not availability_control.get("pass"):
        core_verdict = "not_supported"
        metrics["core_verdict"] = core_verdict
    elif not availability_control.get("complete") and core_verdict == "supported":
        core_verdict = "pending"
        metrics["core_verdict"] = core_verdict
    write_csv_evidence(
        OUTPUT_ROOT / "coverage_matrix.csv",
        ("tier", "operator", "row_type", "document_shape", "condition", "planned_cases",
         "executed_cases", "eligible_cases", "neutral_cases", "detected_cases", "detection_rate",
         "wilson_low", "wilson_high", "class_coverage", "criterion_met"),
        coverage_rows,
    )
    write_evidence(
        OUTPUT_ROOT / "metrics.json", study_id="E-RO3",
        observations={"case_count": len(observations), "condition_count": len(CONDITIONS)},
        metrics=metrics, verdict_value="pending", seeds=seeds,
        limitations=[
            "Synthetic mutation rates are not field error rates.",
            "Semantic equivalence, unit compatibility, and plausible data types remain outside the four-layer claim.",
            f"Core result before supplemental studies: {core_verdict}.",
        ],
    )
    return metrics, core_verdict


def main() -> int:
    metrics, verdict = execute()
    print(
        f"RO3 effectiveness: {metrics['detection_cells']} cells, "
        f"{metrics['server_errors_and_timeouts']} server errors, core={verdict}"
    )
    return 1 if verdict == "not_supported" else 0


if __name__ == "__main__":
    raise SystemExit(main())
