#!/usr/bin/env python3
"""Run the registered RO3 clean-document and single-fault effectiveness study."""

from __future__ import annotations

import argparse
import copy
import json
import logging
import math
import os
import re
import subprocess
import sys
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from math import gcd
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from rdflib import BNode, Graph

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
REPO_ROOT = EVALUATION_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.clear_validation_graphs import clear_custom_graphs, custom_graphs
from validation.common.run_log import event, track
from validation.common import sharding
from validation.common.graph_load import (
    RO3_GRAPHDB_OPERATION_TIMEOUT,
    condition_graph_batches,
    load_condition_graph as _load_condition_graph,
)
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
    cap_partial,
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
    layer_combination_targets,
    layer_severity_map,
    load_catalogue,
    operators,
    pairwise_covering_array,
    pairwise_coverage,
    response_availability,
    response_tuples,
    ten_section_document,
    tier_b_exclusions_by_constraint,
    valid_layer_combinations,
    write_graph,
)
from validation.common import ro3_model_check
from validation.clear_ro_outputs import SCRIPT_OUTPUTS
from validation.common.ro3_oracle import (
    REQUIRED_FIELDS,
    OracleContext,
    evaluate_document,
    is_rfc3987_iri,
    iri_variants,
)


class InvalidUriCounter(logging.Filter):
    """Drop rdflib's invalid-URI warning from the console and count it instead.

    The study sends malformed IRIs on purpose, and rdflib warns each time one is
    turned into a term. The warning carries no information the evidence lacks,
    so it is removed from the log and its count is recorded in the metrics.
    """

    def __init__(self) -> None:
        super().__init__()
        self.count = 0

    def filter(self, record: logging.LogRecord) -> bool:
        if "does not look like a valid URI" in record.getMessage():
            self.count += 1
            return False
        return True


INVALID_URI_WARNINGS = InvalidUriCounter()
logging.getLogger("rdflib.term").addFilter(INVALID_URI_WARNINGS)

LAYER_LABELS = (
    ("completeness", "completeness"), ("iri_syntax", "IRI syntax"),
    ("term_existence", "term existence"), ("applicability", "class-property applicability"),
)


def violation_counter() -> dict[str, dict[str, int]]:
    return {layer: {"warning": 0, "error": 0} for layer, _ in LAYER_LABELS}


def count_violations(counter: dict[str, dict[str, int]], actual_tuples_json: str) -> None:
    """Add the violations production reported for one request to the running totals."""
    for item in json.loads(actual_tuples_json or "[]"):
        severity = "error" if item["severity"] == "error" else "warning"
        counter[item["layer"]][severity] += 1


def progress_line(
    completed: int, total: int, counter: dict[str, dict[str, int]], severities: Mapping[str, str]
) -> str:
    """One progress line, showing each check at the one severity it registers.

    Completeness and applicability warn; IRI syntax and term existence error. The
    line shows that count alone. A report at any other severity is named at the
    end and not left out, because a wrong severity is a finding in its own right.
    """
    parts = ", ".join(
        f"{counter[layer][severities[layer]]} {severities[layer]}s in {label}"
        for layer, label in LAYER_LABELS
    )
    unexpected = sum(
        count
        for layer, _ in LAYER_LABELS
        for severity, count in counter[layer].items()
        if severity != severities[layer]
    )
    line = f"RO3 validation effectiveness: {completed}/{total}: {parts}"
    return f"{line}, {unexpected} at an unregistered severity" if unexpected else line


STUDY = "ro3_validation_effectiveness"
OUTPUT_ROOT = PACKAGE_ROOT / "outputs" / "ro3"
CATALOGUE_PATH = PACKAGE_ROOT / "config" / "ro3_fault_catalogue.yaml"
OBSERVATION_FIELDS = (
    "case_id", "tier", "seed", "condition", "operator", "row_type", "document_shape",
    "target_field", "manifest_sha256", "expected_tuples", "actual_tuples", "incremental_tuples",
    "missing_tuples", "unexpected_tuples", "expected_status", "actual_status", "status_correct",
    "detected", "neutral", "term_available", "applicability_available", "http_status",
    "elapsed_ms", "server_error", "document_json",
    "disagreement_classification", "boundary_behaviour",
)


def should_report_progress(completed: int, total: int, interval: int = 100) -> bool:
    """Report every ``interval`` requests, and once more at the end."""
    return completed == total or completed % interval == 0


def split_class_shards(cases: Sequence[Any], shard_count: int = 5) -> list[list[Any]]:
    """Split classes deterministically into balanced contiguous shards."""
    if shard_count <= 0:
        raise ValueError("shard_count must be greater than zero")
    if shard_count > len(cases):
        raise ValueError("shard_count cannot exceed the number of classes")
    width, remainder = divmod(len(cases), shard_count)
    shards: list[list[Any]] = []
    start = 0
    for index in range(shard_count):
        size = width + (1 if index < remainder else 0)
        shards.append(list(cases[start : start + size]))
        start += size
    return shards


class ParallelProgress:
    """Thread-safe global progress and violation totals for the five shards."""

    def __init__(
        self, total: int, severities: Mapping[str, str], *, interval: int = 100
    ) -> None:
        self.total = total
        self.severities = severities
        self.interval = interval
        self.completed = 0
        self.counter = violation_counter()
        self._lock = threading.Lock()

    def record(self, shard_number: int, observation: Mapping[str, Any]) -> None:
        with self._lock:
            self.completed += 1
            count_violations(self.counter, str(observation["actual_tuples"]))
            if should_report_progress(self.completed, self.total, self.interval):
                print(
                    f"[{shard_number}] "
                    f"{progress_line(self.completed, self.total, self.counter, self.severities)}",
                    flush=True,
                )


def planned_case_count(
    catalogue: Mapping[str, Any], classes_per_seed: Iterable[int], per_seed: int,
    positions: Iterable[int] | None = None,
) -> int:
    """Count the validation requests the loop will send, so progress can show a total.

    Every seed and condition sends one clean document per class, its share of
    each single-fault cell, tier C, the positive controls, the blind spots, the
    boundary controls and the mixed-IRI availability control. Tier B remains an
    exhaustive per-condition set and is emitted by the first seed only.
    """
    single_fault = sum(len(operator.rows) for operator in operators(catalogue)) * 2 * per_seed
    controls = 0
    for control in catalogue["positive_controls"]:
        rule = control["rule"]
        row_types = 1 if rule.get("field") == "uom" or "source" in rule else 2
        controls += row_types * len(rule.get("values", [None]))
    repeated_extra = (
        len(pairwise_covering_array(SHAPE_MODEL)) + controls
        + len(catalogue["blind_spots"]) + len(catalogue["boundary_controls"]) + 1
    )
    first_seed_extra = len(valid_layer_combinations(catalogue))
    total = 0
    classes_per_seed = list(classes_per_seed)
    indexes = list(positions) if positions is not None else list(range(len(classes_per_seed)))
    for index, classes in zip(indexes, classes_per_seed):
        per_condition = classes + single_fault + repeated_extra
        if index == 0:
            per_condition += first_seed_extra
        total += per_condition * len(CONDITIONS)
    return total


def _tuple_json(values: Iterable[ViolationTuple]) -> str:
    return json.dumps([item.as_dict() for item in sorted(values)], sort_keys=True, separators=(",", ":"))


def _clear_condition_graph(client: Ro1ApiClient, named_graph: str) -> None:
    if not named_graph.startswith("urn:arrowmapper:validation:ro3:") or any(
        character in named_graph for character in "<>"
    ):
        raise RuntimeError(f"refusing to drop a non-RO3 validation graph: {named_graph}")
    client.drop_graph(named_graph)


def catalogue_differences(registered: Mapping[str, Any], materialised: Mapping[str, Any]) -> list[str]:
    """Name every registered field the materialised catalogue does not carry unchanged."""
    return sorted(key for key, value in registered.items() if materialised.get(key) != value)


def boundary_behaviour(
    status_code: int, availability: Mapping[str, bool], missing: set, unexpected: set
) -> str:
    """Name what production did with a boundary input, from the response alone."""
    if status_code != 200:
        return f"http_{status_code}"
    if not availability["term_existence"] or not availability["applicability"]:
        return "applicability_unavailable"
    if not missing and not unexpected:
        return "matches_oracle"
    return "unregistered_behaviour"


def _field_value(document: Mapping[str, Any], item: ViolationTuple) -> str:
    for section in document.get("sections", []):
        if str(section.get("id", "")) != item.section_id:
            continue
        if not item.row_id:
            return str((section.get("pcaClass") or {}).get(item.field, ""))
        for plural in ("qualities", "activities"):
            for row in section.get(plural, []):
                if str(row.get("id", "")) == item.row_id:
                    return str(row.get(item.field, ""))
    return ""


def absent_iris(documents: Iterable[Mapping[str, Any]], context: OracleContext) -> set[str]:
    """Well-formed IRIs the oracle predicts the repository does not mention."""
    found: set[str] = set()
    for document in documents:
        for section in document.get("sections", []):
            values = [str((section.get("pcaClass") or {}).get("pcaUri", ""))]
            for row in section.get("qualities", []) + section.get("activities", []):
                values.extend(str(row.get(field, "")) for field in ("pcaUri", "uom"))
            found.update(
                value for value in values
                if value and value != "-" and is_rfc3987_iri(value) and not context.mentioned(value)
            )
    return found


def closure_divergent_iris(client: Ro1ApiClient, values: Iterable[str]) -> set[str]:
    """IRIs the oracle calls absent that the reasoned repository nonetheless mentions.

    The oracle reads the raw files. The repository runs OWL 2 RL, so an IRI can
    exist there only by entailment. Such an IRI is predicted missing and found
    present, which is a divergence of the oracle's reading and not a pipeline
    miss, and it is reported instead of being left to look like one.
    """
    pending = sorted(values)
    divergent: set[str] = set()
    for start in range(0, len(pending), 100):
        chunk = pending[start : start + 100]
        owner = {variant: value for value in chunk for variant in iri_variants(value)}
        listing = " ".join(f"<{variant}>" for variant in owner)
        rows = client.sparql_select(
            f"SELECT DISTINCT ?v WHERE {{ VALUES ?v {{ {listing} }} "
            "{ ?v ?p ?o } UNION { ?s ?p ?v } }"
        )
        divergent.update(owner[row["v"]["value"]] for row in rows if row["v"]["value"] in owner)
    return divergent


def localisation_accuracy(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Score where and how production reported each detected expected violation.

    Each stage is scored over the violations that passed the one before, so a
    wrong severity is not also counted as a wrong row: a violation is detected
    when its layer fired in the document, localised to a section when it fired
    there, to a row when it named the row, to a field when it named the field,
    and its severity is scored last.
    """
    counts = {"layer": 0, "section": 0, "row": 0, "field": 0, "severity": 0}
    deviations: list[dict[str, Any]] = []
    for row in rows:
        actual = [ViolationTuple(**item) for item in json.loads(row["actual_tuples"])]
        for raw in json.loads(row["incremental_tuples"]):
            item = ViolationTuple(**raw)
            same_layer = [value for value in actual if value.layer == item.layer]
            if not same_layer:
                continue
            counts["layer"] += 1
            stages = (
                ("section", lambda v: v.section_id == item.section_id),
                ("row", lambda v: v.row_id == item.row_id),
                ("field", lambda v: v.field == item.field),
                ("severity", lambda v: v.severity == item.severity),
            )
            candidates = same_layer
            failed = ""
            for name, test in stages:
                narrowed = [value for value in candidates if test(value)]
                if not narrowed:
                    failed = name
                    break
                candidates = narrowed
                counts[name] += 1
            if failed and len(deviations) < 100:
                deviations.append({
                    "case_id": row["case_id"], "failed_at": failed, "expected": raw,
                    "reported": [value.as_dict() for value in same_layer][:3],
                })

    def ratio(numerator: int, denominator: int) -> float:
        return numerator / denominator if denominator else 1.0

    return {
        "detected_in_scope_violations": counts["layer"],
        "section_localisation_accuracy": ratio(counts["section"], counts["layer"]),
        "row_localisation_accuracy": ratio(counts["row"], counts["section"]),
        "field_localisation_accuracy": ratio(counts["field"], counts["row"]),
        "severity_accuracy": ratio(counts["severity"], counts["field"]),
        "stage_counts": counts,
        "deviations": deviations,
    }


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
    registered_behaviours: Iterable[str] = (), closure_iris: set[str] = frozenset(),
    frozen_expected: set[ViolationTuple] | None = None,
) -> dict[str, Any]:
    expected_result = evaluate_document(document, context)
    expected = expected_result["tuples"]
    if frozen_expected is not None and frozen_expected != expected:
        # The manifest was written, with its hash, before any request. A case whose
        # expectation changed since then is a harness fault, not a result.
        raise RuntimeError(f"{case_id}: the expectation changed after the manifest was frozen")
    incremental = expected - (baseline or set())
    status_code, response, server_error, elapsed = _call(client, document)
    actual = response_tuples(response)
    availability = response_availability(response)
    neutral = operator != "CLEAN" and not incremental
    detected = neutral or incremental.issubset(actual)
    missing = expected - actual
    unexpected = actual - expected
    disagreement_classification = ""
    behaviour = ""
    if tier == "boundary":
        behaviour = boundary_behaviour(status_code, availability, missing, unexpected)
        if behaviour not in set(registered_behaviours):
            disagreement_classification = "unregistered_policy_question"
        elif missing or unexpected:
            disagreement_classification = "registered_boundary"
    elif missing or unexpected:
        disagreement_classification = "production_defect"
        if closure_iris and any(
            item.layer == "term_existence" and _field_value(document, item) in closure_iris
            for item in missing
        ):
            disagreement_classification = "oracle_closure_divergence"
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
        "boundary_behaviour": behaviour,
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
    if not re.fullmatch(r"arrow_mapper_validation_test_graphdb(?:_ro[1-5](?:_s[0-9]+)?)?", container):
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
            "reported_tuples": [item.as_dict() for item in sorted(response_tuples(response))],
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


def _positive_control(
    document: dict[str, Any], control: Mapping[str, Any], row_type: str, value_index: int = 0
) -> dict[str, Any]:
    """Build a positive control from its registered rule."""
    rule = control["rule"]
    result = copy.deepcopy(document)
    rows = result["sections"][0]["qualities" if row_type == "quality" else "activities"]
    row = rows[0]
    if "value" in rule:
        row[rule["field"]] = rule["value"]
    elif "values" in rule:
        row[rule["field"]] = rule["values"][value_index]
    elif "replace" in rule:
        old, new = rule["replace"]
        row[rule["field"]] = str(row[rule["field"]]).replace(old, new, 1)
    elif "ensure_suffix" in rule:
        suffix = str(rule["ensure_suffix"])
        row[rule["field"]] = str(row[rule["field"]]).rstrip(suffix) + suffix
    elif rule.get("duplicate_row"):
        duplicate = copy.deepcopy(row)
        duplicate["id"] = f"{duplicate['id']}-duplicate"
        rows.append(duplicate)
    return result


def _blind_spot(
    document: dict[str, Any], blind_spot: Mapping[str, Any], population, source_oracle
) -> dict[str, Any]:
    """Build a semantic blind-spot input from its registered rule."""
    rule = blind_spot["rule"]
    result = copy.deepcopy(document)
    section = result["sections"][0]
    quality = section["qualities"][0]
    if "swap" in rule:
        rows = section["qualities"]
        first, second = rule["rows"]
        if len(rows) <= second:
            duplicate = copy.deepcopy(rows[0])
            duplicate["id"] = f"{duplicate['id']}-swap"
            duplicate["pcaUri"] = population.qualities[1].uri
            duplicate["pcaName"] = population.qualities[1].label
            duplicate["internalUri"] = rows[0]["internalUri"]
            rows.append(duplicate)
        field = rule["swap"]
        rows[first][field], rows[second][field] = rows[second][field], rows[first][field]
    elif rule.get("other_term_internal"):
        # The company's own address for a different PCA term: nothing in layers 3
        # and 4 reads it, so the application must stay as silent as for the base.
        other = next(term for term in population.qualities if term.uri != quality["pcaUri"])
        quality[rule["field"]] = internal_iri(other.uri, "quality")
    elif "source" in rule:
        alternatives = sorted({
            unit.uri
            for term in population.qualities
            if term.uri != quality["pcaUri"]
            for unit in entailed_units(source_oracle, term.uri)
            if unit.uri and unit.uri != quality.get(rule["field"])
        })
        if not alternatives:
            raise RuntimeError(f"{blind_spot['id']} could not find an existing incompatible unit candidate")
        quality[rule["field"]] = alternatives[0]
    else:
        quality[rule["field"]] = rule["value"]
    return result


def _boundary_control(document: dict[str, Any], boundary: Mapping[str, Any]) -> dict[str, Any]:
    """Build a boundary input from its registered rule."""
    rule = boundary["rule"]
    result = copy.deepcopy(document)
    if "request" in rule:
        return dict(rule["request"])
    if "sections" in rule:
        result["sections"] = copy.deepcopy(rule["sections"])
    elif "pcaClass" in rule:
        result["sections"][0]["pcaClass"] = rule["pcaClass"]
    elif rule.get("field") == "pcaClass.pcaUri":
        result["sections"][0]["pcaClass"]["pcaUri"] = rule["value"]
    else:
        raise RuntimeError(f"unrecognised boundary rule for {boundary['id']}")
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
            "neutral_share": (len(members) - len(eligible)) / len(members) if members else "",
            "detected_cases": detected, "detection_rate": "" if rate is None else rate,
            "wilson_low": low, "wilson_high": high, "class_coverage": len(class_ids),
            "target_fields": ";".join(
                f"{name}:{count}" for name, count in sorted(
                    (field, sum(row["target_field"] == field for row in members))
                    for field in {row["target_field"] for row in members}
                )
            ),
            "criterion_met": passes,
        })

    # The required set is the independent enumerator's, not the generator's, so an
    # enumerator that is wrong in the generator cannot certify itself.
    required_sets = ro3_model_check.valid_combinations(catalogue)
    tier_b_required = len(required_sets)
    if tier_b_required != len(valid_layer_combinations(catalogue)):
        raise RuntimeError("the generator and the independent enumerator disagree on tier B")
    tier_c_array = pairwise_covering_array(SHAPE_MODEL)
    tier_c_pair_coverage = pairwise_coverage(tier_c_array, SHAPE_MODEL)
    tier_c_required = len(tier_c_array) * int(catalogue["sampling"]["registered_seed_count"])
    interaction_complete = True
    for condition in CONDITIONS:
        for tier, required in (("B", tier_b_required), ("C", tier_c_required)):
            executed = sum(row["tier"] == f"tier_{tier.lower()}" and row["condition"] == condition for row in rows)
            complete = executed == required
            if tier == "B":
                # The executed set has to be the required set, so a reordering or
                # an off-by-one that kept the count would still be caught.
                executed_sets = {
                    frozenset(str(row["operator"]).split("+")) for row in rows
                    if row["tier"] == "tier_b" and row["condition"] == condition
                }
                complete = complete and executed_sets == required_sets
            interaction_complete = interaction_complete and complete
            coverage_rows.append({
                "tier": tier, "operator": "ALL", "row_type": "mixed", "document_shape": "mixed",
                "condition": condition, "planned_cases": required, "executed_cases": executed,
                "eligible_cases": executed, "neutral_cases": 0, "neutral_share": 0.0,
                "detected_cases": sum(
                    bool(row["detected"]) for row in rows
                    if row["tier"] == f"tier_{tier.lower()}" and row["condition"] == condition
                ),
                "detection_rate": "", "wilson_low": "", "wilson_high": "", "class_coverage": "",
                "target_fields": "", "criterion_met": complete,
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
        # A condition with no clean documents has no rate. That is an incomplete
        # run, which `clean_complete` reports, and not an observed failure.
        rate = false_positives / len(members) if members else None
        low, high = wilson_interval(false_positives, len(members)) if members else (0.0, 1.0)
        rate_passes = rate is None or rate <= float(catalogue["acceptance"]["maximum_clean_false_positive_rate"])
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
    localisation = localisation_accuracy(eligible)
    severity_accuracy = localisation["severity_accuracy"]
    localisation_perfect = all(
        localisation[name] == 1.0
        for name in (
            "section_localisation_accuracy", "row_localisation_accuracy",
            "field_localisation_accuracy", "severity_accuracy",
        )
    )
    scored_rows = [
        row for row in rows
        if row["tier"] in {"clean", "single_fault", "tier_b", "tier_c", "availability_down"}
    ]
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
        # The detection set is the (layer, field) pairs the operator's faults
        # were actually caught at, so operators merge only when production
        # catches them in exactly the same places.
        layers = tuple(sorted({
            (item["layer"], item["field"]) for row in members
            for item in json.loads(row["actual_tuples"])
            if item in json.loads(row["incremental_tuples"])
        }))
        all_members = [row for row in rows if row["tier"] == "single_fault" and row["operator"] == operator]
        per_operator[operator] = {
            "eligible": len(members), "detected": detected,
            "neutral": len(all_members) - len(members),
            "neutral_share": (len(all_members) - len(members)) / len(all_members) if all_members else None,
            "rate": detected / len(members) if members else None,
            "detection_set": [list(pair) for pair in layers],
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
    layer_of = {item["id"]: item["layer"] for item in catalogue["operators"]}
    coupling_misses: list[dict[str, Any]] = []
    for row in rows:
        if row["tier"] != "tier_b" or bool(row["detected"]):
            continue
        constituents = {
            layer_of[value]: value for value in str(row["operator"]).split("+") if value in layer_of
        }
        reported = {tuple(sorted(item.items())) for item in json.loads(row["actual_tuples"])}
        for item in json.loads(row["incremental_tuples"]):
            if tuple(sorted(item.items())) in reported:
                continue
            constituent = constituents.get(item["layer"])
            alone = per_operator.get(constituent, {}).get("rate") if constituent else None
            # A fault always detected alone and missed in this combination is a
            # coupling miss; a missing tuple in a layer with no selected operator
            # is a cascade from another fault and is named as such.
            if constituent is None or alone == 1.0:
                coupling_misses.append({
                    "case_id": row["case_id"], "constituent": constituent or "cascade",
                    "missing": item, "single_fault_rate": alone,
                })
    raw_tier_b = math.prod(
        1 + sum(operator.layer == layer for operator in operators(catalogue)) for layer in LAYERS
    ) - 1
    validate_failure = (
        (bool(cell_rate_passes) and not all(cell_rate_passes))
        or not all(false_positive_rate_passes)
        or positive_failures != 0 or mixed_availability_failures != 0
        or server_errors != 0
    )
    validate_complete = (
        bool(cell_passes) and all(cell_passes) and all(false_positive_passes)
        and server_errors == 0 and interaction_complete and positive_failures == 0
        and mixed_availability_failures == 0 and unclassified_disagreements == 0
    )
    severity_failure = not localisation_perfect
    severity_complete = bool(eligible) and localisation_perfect
    shortened = cases_per_cell(catalogue) < required_count

    def claim(failure: bool, complete: bool) -> str:
        return "not_supported" if failure else "supported" if complete and not shortened else "pending"

    claim_verdicts = {
        "C-RQ-VALIDATE": claim(validate_failure, validate_complete),
        "C-RQ-SEVERITY": claim(severity_failure, severity_complete),
    }
    core_verdict = (
        "not_supported" if "not_supported" in claim_verdicts.values()
        else "supported" if set(claim_verdicts.values()) == {"supported"}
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
        "section_localisation_accuracy": localisation["section_localisation_accuracy"],
        "row_localisation_accuracy": localisation["row_localisation_accuracy"],
        "field_localisation_accuracy": localisation["field_localisation_accuracy"],
        "localisation_stage_counts": localisation["stage_counts"],
        "localisation_deviations": localisation["deviations"],
        "detected_expected_violation_count": localisation["detected_in_scope_violations"],
        "expected_violation_count": len(expected_items),
        "claim_verdicts": claim_verdicts,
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
        "neutral_by_tier": {
            tier: {
                "cases": sum(row["tier"] == tier for row in rows),
                "neutral": sum(row["tier"] == tier and bool(row["neutral"]) for row in rows),
            }
            for tier in sorted({row["tier"] for row in rows})
        },
        "neutral_by_condition": {
            condition: {
                "single_fault_cases": sum(
                    row["tier"] == "single_fault" and row["condition"] == condition for row in rows
                ),
                "neutral": sum(
                    row["tier"] == "single_fault" and row["condition"] == condition and bool(row["neutral"])
                    for row in rows
                ),
            }
            for condition in CONDITIONS
        },
        "per_operator_detection": per_operator,
        "macro_detection_rate": macro_detection,
        "merged_detection_rate": sum(merged_rates) / len(merged_rates) if merged_rates else None,
        "merged_detection_groups": [
            {"detection_set": [list(pair) for pair in signature], "operators": operator_ids}
            for signature, operator_ids in sorted(detection_signatures.items())
        ],
        "coupling_misses": coupling_misses,
        "field_by_layer": field_layer_matrix(),
        "tier_b_valid_combinations": tier_b_required,
        "tier_b_raw_combinations": raw_tier_b,
        "tier_b_constraint_exclusions": raw_tier_b - tier_b_required,
        "tier_b_exclusions_by_constraint": tier_b_exclusions_by_constraint(catalogue),
        "tier_b_complete": interaction_complete,
        "tier_c_rows_per_seed": len(tier_c_array),
        "tier_c_rows": tier_c_required,
        "tier_c_pairwise_coverage": tier_c_pair_coverage,
        "core_verdict": core_verdict,
        "shortened_run": shortened,
        "cell_size_complete": bool(cell_size_passes) and all(cell_size_passes),
        "clean_tier_complete": all(clean_complete),
        "supplemental_complete": False,
    }
    return metrics, coverage_rows, core_verdict


def execute(
    *, seed_indexes: str | None = None, shard_out: str | None = None, merge_from: str | None = None,
    availability: bool | None = None,
) -> tuple[dict[str, Any], str] | None:
    catalogue = load_catalogue(CATALOGUE_PATH)
    absent_scripts = [
        name for name in SCRIPT_OUTPUTS if name.startswith("ro3_") and not (PACKAGE_ROOT / name).is_file()
    ]
    if absent_scripts:
        raise RuntimeError(f"RO3 declares study scripts that are not on disk: {absent_scripts}")
    preregistration = json.loads(
        (PACKAGE_ROOT / "config" / "preregistration.yaml").read_text(encoding="utf-8")
    )
    registration = next(item for item in preregistration["studies"] if item["id"] == "E-RO3")
    catalogue_input = next(
        item for item in registration["inputs"]
        if item["path"].endswith("config/ro3_fault_catalogue.yaml")
    )
    # The catalogue is a development file and carries no registered hash; if one is registered, it must match.
    registered_hash = catalogue_input.get("sha256")
    actual_catalogue_hash = sha256_file(CATALOGUE_PATH)
    if registered_hash and actual_catalogue_hash != str(registered_hash).lower():
        raise RuntimeError(
            "RO3 fault catalogue changed after preregistration: "
            f"expected {registered_hash}, received {actual_catalogue_hash}"
        )
    if {name: tuple(values) for name, values in catalogue["required_fields"].items()} != REQUIRED_FIELDS:
        raise RuntimeError("the oracle's required-field table differs from the registered catalogue")
    seed_book = registered_seed_book(PACKAGE_ROOT)
    seeds = seed_book.for_group("ro3")
    registered_seed_count = int(catalogue["sampling"]["registered_seed_count"])
    if len(seeds) != registered_seed_count:
        raise RuntimeError(
            f"RO3 registered {registered_seed_count} seeds but the seed book supplied {len(seeds)}"
        )
    population, source_oracle = load_population(REPO_ROOT)
    population.assert_registered_counts()
    all_cases = build_registered_cases(population, seeds)
    cases_by_seed = {seed: [case for case in all_cases if case.seed == seed] for seed in seeds}
    stride = int(catalogue["sampling"]["class_stride"])
    for seed_cases_check in cases_by_seed.values():
        if gcd(stride, len(seed_cases_check)) != 1:
            raise RuntimeError(
                f"registered class_stride {stride} is not coprime with {len(seed_cases_check)} classes"
            )
    boundary_behaviours = {
        str(item["id"]): tuple(item["behaviours"]) for item in catalogue["boundary_controls"]
    }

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
    if not shard_out:
        catalogue_output = write_json_atomic(OUTPUT_ROOT / "fault_catalogue.json", materialised_catalogue)
        write_text_atomic(
            catalogue_output.with_suffix(catalogue_output.suffix + ".sha256"),
            f"{sha256_file(catalogue_output)}  {catalogue_output.name}\n",
        )
        drifted = catalogue_differences(
            catalogue, json.loads(catalogue_output.read_text(encoding="utf-8"))
        )
        if drifted:
            raise RuntimeError(f"fault_catalogue.json differs from the registered catalogue in: {drifted}")

    parallel_workers = int(catalogue["sampling"].get("parallel_workers", 5))
    
    class_shards_by_seed = {
        seed: split_class_shards(cases_by_seed[seed], parallel_workers) for seed in seeds
    }
    shard_sizes = [len(shard) for shard in class_shards_by_seed[seeds[0]]]
    if any([len(shard) for shard in class_shards_by_seed[seed]] != shard_sizes for seed in seeds):
        raise RuntimeError("RO3 class shard sizes differ between registered seeds")

    per_seed = int(catalogue["sampling"]["cases_per_seed_per_cell"])
    if merge_from:
        shards = sharding.read_shards(merge_from, STUDY)
        sharding.merged_seeds(shards)
        rank = {seed: position for position, seed in enumerate(seeds)}
        state = {
            "observations": sharding.order_by_seed(
                [row for shard in shards for row in shard["data"]["observations"]], seeds
            ),
            "condition_batch_size": shards[0]["data"]["condition_batch_size"],
            "condition_batch_loads": sum(shard["data"]["condition_batch_loads"] for shard in shards),
            "oracle_sensitivity_checks": sum(shard["data"]["oracle_sensitivity_checks"] for shard in shards),
            "oracle_sensitivity_failures": sum(shard["data"]["oracle_sensitivity_failures"] for shard in shards),
            "closure_divergent": sorted({iri for shard in shards for iri in shard["data"]["closure_divergent"]}),
            "invalid_uri_warnings": sum(shard["data"]["invalid_uri_warnings"] for shard in shards),
            "availability_control": next(
                (shard["data"]["availability_control"] for shard in shards if shard["data"]["availability_control"]),
                {"complete": False, "status": "not_run"},
            ),
            "auth": {
                "administrator": {
                    key: sum(shard["data"]["auth"]["administrator"][key] for shard in shards)
                    for key in ("logins", "reauthentications")
                },
                "parallel_users": [
                    {"shard": number, **user}
                    for number, user in enumerate(
                        (user for shard in shards for user in shard["data"]["auth"]["parallel_users"]), 1
                    )
                ],
            },
            "positions": sorted(rank[seed] for shard in shards for seed in shard["seeds"]),
        }
        return _finish(
            state, catalogue=catalogue, population=population, source_oracle=source_oracle, seeds=seeds,
            cases_by_seed=cases_by_seed, parallel_workers=parallel_workers, shard_sizes=shard_sizes,
            per_seed=per_seed,
        )
    chosen_positions = {position - 1 for position, _ in sharding.select(seeds, seed_indexes)}

    admin = Ro1ApiClient.from_environment()
    users = [Ro1ApiClient.from_environment() for _ in range(parallel_workers)]
    admin.login_fixture_admin()
    for user in users:
        user.login_fixture_user()
    present = custom_graphs(admin)
    if present:
        raise RuntimeError(f"RO3 requires an empty custom-graph boundary; found {present}")

    observations: list[dict[str, Any]] = []
    registered_ops = operators(catalogue)
    operators_by_id = {operator.id: operator for operator in registered_ops}
    per_cell = cases_per_cell(catalogue)
    if per_seed * len(seeds) != per_cell:
        raise RuntimeError(
            "RO3 cases_per_seed_per_cell multiplied by the registered seed count "
            "must equal cases_per_cell"
        )
    layer_severities = layer_severity_map(catalogue)
    total_cases = planned_case_count(
        catalogue, [len(cases_by_seed[seed]) for index, seed in enumerate(seeds) if index in chosen_positions],
        per_seed, positions=sorted(chosen_positions),
    )
    progress = ParallelProgress(total_cases, layer_severities)
    oracle_sensitivity_checks = 0
    oracle_sensitivity_failures = 0
    # Bounded like RO2's template batches, and overridable for the same reason:
    # the right size depends on how fast the host's GraphDB materialises, not on
    # anything registered, so a diagnosis run can change it without touching the
    # registered design. Recorded in the evidence so a run is reproducible.
    condition_batch_size = int(os.environ.get("ARROWMAPPER_RO3_CONDITION_BATCH_SIZE", "500"))
    if condition_batch_size <= 0:
        raise ValueError("ARROWMAPPER_RO3_CONDITION_BATCH_SIZE must be greater than zero")
    condition_batch_loads = 0
    closure_divergent_all: set[str] = set()

    for seed_index, seed in enumerate(seeds):
        if seed_index not in chosen_positions:
            continue
        event(f"seed {seed} ({seed_index + 1}/{len(seeds)}): generating the template and starting the five conditions")
        seed_cases = cases_by_seed[seed]
        shard_for_class = {
            case.class_uri: shard_index
            for shard_index, shard in enumerate(class_shards_by_seed[seed])
            for case in shard
        }
        generation = admin.generate(
            name=f"ro3-template-{seed}",
            mapped_classes=[case.as_api_mapping() for case in seed_cases],
        )
        turtle, _ = admin.download(str(generation["file_id"]))
        generated_graph = parse_turtle(turtle)

        for condition in CONDITIONS:
            event(f"seed {seed}, condition {condition}: installing the condition graph")
            # Named before it is used: the drop clears any graph a previous run
            # left under this seed and condition, so it has to address the graph
            # this iteration is about to write.
            graph_name = f"urn:arrowmapper:validation:ro3:{seed}:{condition}"
            _clear_condition_graph(admin, graph_name)
            # The company half comes from the deterministic builder and the
            # template half is the one the application actually generated, so
            # the oracle's reference graph is exactly what is installed and
            # never the evaluation's model of what should have been.
            condition_graph = combined_condition_graph(
                seed_cases, condition, seed, template=generated_graph,
                superclasses=source_oracle.transitive_superclasses,
            )
            graph_path = OUTPUT_ROOT / "artifacts" / "conditions" / f"{seed}-{condition}.ttl"
            write_graph(graph_path, condition_graph)
            condition_batch_loads += _load_condition_graph(
                admin, condition_graph, graph_name, batch_size=condition_batch_size
            )
            context = OracleContext.from_graphs(source_oracle.graph, condition_graph)
            # An oracle that knows no ontology at all: it expects every PCA term to be
            # absent, so its comparison with production must fail.
            wrong_context = OracleContext.from_graphs()
            condition_start = len(observations)

            manifest_rows: list[dict[str, Any]] = []
            frozen: dict[str, set[ViolationTuple]] = {}
            scheduled: list[tuple[str, str, FaultOperator | None, str, int, dict[str, Any], set[ViolationTuple], str]] = []
            for case_index, case in enumerate(seed_cases):
                document = clean_document(case, source_oracle, case_index=case_index)
                scheduled.append((f"clean-{seed}-{condition}-{case_index:03d}", "clean", None, "", 1, document, set(), ""))

            for op_index, operator in enumerate(registered_ops):
                for row_type in operator.rows:
                    for shape in (1, 10):
                        for local_index in range(per_seed):
                            class_index = (op_index * 37 + local_index * stride + seed_index) % len(seed_cases)
                            case = seed_cases[class_index]
                            clean = clean_document(case, source_oracle, case_index=local_index)
                            baseline = evaluate_document(clean, context)["tuples"]
                            mutated, target = apply_operator(
                                clean, operator, row_type, population=population,
                                case_index=seed_index * per_seed + local_index,
                                mentioned=context.mentioned, applicable=context.applicable,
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

            # Every seed receives tier C and the registered controls. Tier B is
            # already exhaustive over its constrained interaction model, so it
            # is emitted once per condition by the first seed only.
            if seed_cases:
                tier_b_combinations = (
                    valid_layer_combinations(catalogue) if seed_index == 0 else ()
                )
                for combo_index, combination in enumerate(tier_b_combinations):
                    case = seed_cases[(combo_index * stride) % len(seed_cases)]
                    clean = clean_document(case, source_oracle, case_index=20000 + combo_index)
                    baseline = evaluate_document(clean, context)["tuples"]
                    mutated = clean
                    selected_ids = [value for value in combination if value != "NONE"]
                    # Each operator is placed on a (row type, field) that satisfies
                    # the four registered constraints, cycling through the feasible
                    # placements so the combinations reach every field they can.
                    placement = layer_combination_targets(catalogue, combination, combo_index)
                    for offset, operator_id in enumerate(selected_ids):
                        selected = operators_by_id[operator_id]
                        row_type, field = placement[operator_id]
                        mutated, _ = apply_operator(
                            mutated, selected, row_type, population=population,
                            case_index=combo_index + offset, target_field=field,
                            mentioned=context.mentioned, applicable=context.applicable,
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
                    iri_fields = {"internalUri", "pcaUri"}
                    # "other" means a field that is not one of the two IRI fields,
                    # so it is realised by an operator that targets such a field.
                    if desired == "other":
                        matching = [op for op in candidates if not set(op.fields) & iri_fields]
                    else:
                        matching = [op for op in candidates if desired in op.fields]
                    if not matching:
                        raise RuntimeError(f"no registered operator realises target field {desired!r}")
                    selected = matching[array_index % len(matching)]
                    mutated, target = apply_operator(
                        clean, selected, parameters["row_type"], population=population,
                        case_index=array_index, row_index=position,
                        target_field=None if desired == "other" else desired,
                        mentioned=context.mentioned, applicable=context.applicable,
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
                        f"tier-c-{seed}-{condition}-{array_index:04d}", "tier_c", synthetic,
                        parameters["row_type"], int(parameters["document_shape"]), mutated,
                        baseline, target["field"],
                    ))

                # Positive controls guard against indiscriminate rejection.
                base_case = next(
                    case for case in seed_cases
                    if len(case.qualities) >= 2
                    and len({
                        (
                            context.mentioned(term.uri),
                            context.applicable(case.class_uri, term.uri, "quality"),
                        )
                        for term in case.qualities[:2]
                    }) == 1
                )
                base_document = clean_document(base_case, source_oracle, case_index=50000)
                base_expected = evaluate_document(base_document, context)["tuples"]
                for control in catalogue.get("positive_controls", []):
                    control_id = str(control["id"])
                    control_rule = control["rule"]
                    inherited_control = "source" in control_rule
                    row_types = (
                        ("quality",) if control_rule.get("field") == "uom" else ("quality", "activity")
                    )
                    if inherited_control:
                        # The clean all-class template already exercises named
                        # superclass entailment wherever the source hierarchy
                        # supplies it; retain one diagnostic row here.
                        row_types = ("quality",)
                    for row_type in row_types:
                        mutated = _positive_control(base_document, control, row_type)
                        if inherited_control:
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
                            f"positive-{seed}-{condition}-{control_id}-{row_type}", "positive_control",
                            synthetic, row_type, 1, mutated, base_expected, "",
                        ))
                        for value_index, value in enumerate(control_rule.get("values", [])[1:], 1):
                            variant = _positive_control(base_document, control, row_type, value_index)
                            suffix = "-empty" if value == "" else f"-v{value_index}"
                            scheduled.append((
                                f"positive-{seed}-{condition}-{control_id}-{row_type}{suffix}",
                                "positive_control", synthetic, row_type, 1,
                                variant, base_expected, str(control_rule["field"]),
                            ))

                for blind_entry in catalogue.get("blind_spots", []):
                    blind_spot = blind_entry["id"]
                    mutated = _blind_spot(
                        base_document, blind_entry, population, source_oracle
                    )
                    synthetic = FaultOperator(
                        id=str(blind_spot), layer="blind_spot", rows=("quality",), fields=("",),
                        severity="warning", mutation="pre_applied",
                    )
                    scheduled.append((
                        f"blind-{seed}-{condition}-{blind_spot}", "blind_spot", synthetic,
                        "quality", 1, mutated, base_expected, "",
                    ))

                for boundary_entry in catalogue.get("boundary_controls", []):
                    boundary = boundary_entry["id"]
                    mutated = _boundary_control(base_document, boundary_entry)
                    synthetic = FaultOperator(
                        id=str(boundary), layer="boundary", rows=("section",), fields=("pcaUri",),
                        severity="error", mutation="pre_applied",
                    )
                    scheduled.append((
                        f"boundary-{seed}-{condition}-{boundary}", "boundary", synthetic,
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
                    f"availability-{seed}-{condition}-mixed-iri", "availability_control",
                    mixed_control, "quality", 1, mixed, base_expected, "internalUri",
                ))

            for case_id, tier, operator, row_type, shape, document, baseline, target_field in scheduled:
                expected = evaluate_document(document, context)
                frozen[case_id] = expected["tuples"]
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

            divergent = closure_divergent_iris(
                admin, absent_iris((item[5] for item in scheduled), context)
            )
            closure_divergent_all |= divergent

            shard_schedules = [[] for _ in range(parallel_workers)]
            for scheduled_case in scheduled:
                document = scheduled_case[5]
                sections = document.get("sections") or []
                class_uri = str((sections[0].get("pcaClass") or {}).get("pcaUri", "")) if sections else ""
                # Classless boundary controls cannot be assigned by class. Keep
                # them deterministic and balanced without changing class shards.
                shard_index = shard_for_class.get(
                    class_uri, sum(scheduled_case[0].encode("utf-8")) % parallel_workers
                )
                shard_schedules[shard_index].append(scheduled_case)

            def run_shard(shard_index: int) -> list[dict[str, Any]]:
                shard_rows: list[dict[str, Any]] = []
                for (
                    case_id, tier, operator, row_type, shape, document, baseline, target_field
                ) in shard_schedules[shard_index]:
                    row = _observe(
                        client=users[shard_index], document=document, context=context,
                        case_id=case_id, tier=tier, seed=seed, condition=condition,
                        operator=operator.id if operator else "CLEAN", row_type=row_type,
                        shape=shape, target_field=target_field, baseline=baseline,
                        manifest_sha256=manifest_digest,
                        registered_behaviours=boundary_behaviours.get(
                            operator.id if operator else "", ()
                        ),
                        closure_iris=divergent, frozen_expected=frozen[case_id],
                    )
                    shard_rows.append(row)
                    progress.record(shard_index + 1, row)
                return shard_rows

            with ThreadPoolExecutor(
                max_workers=parallel_workers, thread_name_prefix="ro3-class-shard"
            ) as executor:
                shard_results = list(executor.map(run_shard, range(parallel_workers)))
            rows_by_id = {
                row["case_id"]: row for shard_rows in shard_results for row in shard_rows
            }
            if len(rows_by_id) != len(scheduled):
                raise RuntimeError(
                    "RO3 parallel shards returned a duplicate or omitted scheduled case identifier"
                )
            # Completion order is deliberately discarded so the evidence remains
            # byte-stable relative to the registered schedule.
            observations.extend(rows_by_id[item[0]] for item in scheduled)
            # The empty-graph oracle goes through the same comparison as the
            # real one: production's actual tuples against its expectation. The
            # comparison has to fail for some clean document and for some faulty
            # one, otherwise it could not have failed for the real oracle either.
            produced = observations[condition_start:]
            for group in ("clean", "single_fault"):
                oracle_sensitivity_checks += 1
                members = [row for row in produced if row["tier"] == group][:200]
                sensitivity_detected = any(
                    evaluate_document(json.loads(row["document_json"]), wrong_context)["tuples"]
                    != {ViolationTuple(**item) for item in json.loads(row["actual_tuples"])}
                    for row in members
                )
                oracle_sensitivity_failures += not sensitivity_detected
            clear_custom_graphs(admin)
            leftover = custom_graphs(admin)
            if leftover:
                raise RuntimeError(f"RO3 condition graph drop left graphs behind: {leftover}")

    if progress.completed != total_cases:
        raise RuntimeError(
            f"RO3 parallel schedule executed {progress.completed} of {total_cases} planned requests"
        )

    # GraphDB is stopped once for the whole study, so a divided run asks exactly one worker to do it.
    run_availability = availability if availability is not None else not shard_out
    if run_availability:
        availability_document = clean_document(cases_by_seed[seeds[0]][0], source_oracle, case_index=60000)
        availability_control = _graphdb_unavailability_control(users[0], availability_document)
    else:
        availability_control = {}
    state = {
        "observations": observations,
        "condition_batch_size": condition_batch_size,
        "condition_batch_loads": condition_batch_loads,
        "oracle_sensitivity_checks": oracle_sensitivity_checks,
        "oracle_sensitivity_failures": oracle_sensitivity_failures,
        "closure_divergent": sorted(closure_divergent_all),
        "invalid_uri_warnings": INVALID_URI_WARNINGS.count,
        "availability_control": availability_control,
        "auth": {
            "administrator": {"logins": admin.login_count, "reauthentications": admin.reauthentication_count},
            "parallel_users": [
                {"logins": client.login_count, "reauthentications": client.reauthentication_count}
                for client in users
            ],
        },
        "positions": sorted(chosen_positions),
    }
    if shard_out:
        sharding.write_shard(
            shard_out, STUDY, state, seeds=[seed for index, seed in enumerate(seeds) if index in chosen_positions]
        )
        print(f"RO3 effectiveness shard written: {len(chosen_positions)} seed(s), {len(observations)} rows to {shard_out}")
        return None
    return _finish(
        state, catalogue=catalogue, population=population, source_oracle=source_oracle, seeds=seeds,
        cases_by_seed=cases_by_seed, parallel_workers=parallel_workers, shard_sizes=shard_sizes, per_seed=per_seed,
    )


def _finish(
    state: dict[str, Any], *, catalogue: Mapping[str, Any], population: Any, source_oracle: Any,
    seeds: list[int], cases_by_seed: Mapping[int, Any], parallel_workers: int, shard_sizes: list[int],
    per_seed: int,
) -> tuple[dict[str, Any], str]:
    """Everything after the requests: the availability row, metrics, verdict and evidence files."""
    observations = list(state["observations"])
    condition_batch_size = state["condition_batch_size"]
    condition_batch_loads = state["condition_batch_loads"]
    oracle_sensitivity_checks = state["oracle_sensitivity_checks"]
    oracle_sensitivity_failures = state["oracle_sensitivity_failures"]
    availability_control = state["availability_control"] or {"complete": False, "status": "not_run"}
    positions = state["positions"]
    layer_severities = layer_severity_map(catalogue)
    total_cases = planned_case_count(
        catalogue, [len(cases_by_seed[seeds[index]]) for index in positions], per_seed, positions=positions,
    )
    reported_counter = violation_counter()
    for row in observations:
        count_violations(reported_counter, str(row["actual_tuples"]))
    completed = len(observations)
    if completed != total_cases:
        raise RuntimeError(f"RO3 parallel schedule executed {completed} of {total_cases} planned requests")
    availability_document = clean_document(cases_by_seed[seeds[0]][0], source_oracle, case_index=60000)

    if availability_control.get("complete"):
        down = {"term_existence": False, "applicability": False}
        expected_down = evaluate_document(
            availability_document, OracleContext.from_graphs(source_oracle.graph), down
        )
        reported_down = {
            ViolationTuple(**item) for item in availability_control.get("reported_tuples", [])
        }
        observations.append({
            "case_id": "availability-graphdb-down", "tier": "availability_down", "seed": seeds[0],
            "condition": "ALL", "operator": "GRAPHDB-DOWN", "row_type": "quality",
            "document_shape": 1, "target_field": "", "manifest_sha256": "",
            "expected_tuples": _tuple_json(expected_down["tuples"]),
            "actual_tuples": _tuple_json(reported_down), "incremental_tuples": "[]",
            "missing_tuples": _tuple_json(expected_down["tuples"] - reported_down),
            "unexpected_tuples": _tuple_json(reported_down - expected_down["tuples"]),
            "expected_status": expected_down["overall_status"],
            "actual_status": str(availability_control.get("overall_status", "unavailable")),
            "status_correct": availability_control.get("overall_status") == expected_down["overall_status"],
            "detected": False, "neutral": False,
            "term_available": availability_control.get("term_status") != "unavailable",
            "applicability_available": availability_control.get("applicability_status") != "unavailable",
            "http_status": availability_control.get("http_status", 0),
            "elapsed_ms": availability_control.get("elapsed_ms", 0),
            "server_error": availability_control.get("error", ""),
            "document_json": json.dumps(availability_document, sort_keys=True, ensure_ascii=False),
            "disagreement_classification": "", "boundary_behaviour": "",
        })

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
    metrics["condition_batch_size"] = condition_batch_size
    metrics["condition_batch_loads"] = condition_batch_loads
    metrics["parallel_workers"] = parallel_workers
    metrics["class_shard_sizes"] = shard_sizes
    metrics["parallel_requests_completed"] = completed
    metrics["reported_violations_by_layer"] = reported_counter
    metrics["invalid_uri_warnings_suppressed"] = state["invalid_uri_warnings"]
    metrics["closure_divergent_iri_count"] = len(state["closure_divergent"])
    metrics["closure_divergent_iris"] = sorted(state["closure_divergent"])
    metrics["authentication"] = {
        "administrator": dict(state["auth"]["administrator"]),
        "standard_user": {
            "logins": sum(user["logins"] for user in state["auth"]["parallel_users"]),
            "reauthentications": sum(user["reauthentications"] for user in state["auth"]["parallel_users"]),
        },
        "parallel_users": [
            {"shard": number, "logins": user["logins"], "reauthentications": user["reauthentications"]}
            for number, user in enumerate(state["auth"]["parallel_users"], 1)
        ],
    }
    metrics["wrong_graph_oracle_checks"] = oracle_sensitivity_checks
    metrics["wrong_graph_oracle_failures"] = oracle_sensitivity_failures
    metrics["graphdb_unavailability_control"] = availability_control
    claim_verdicts = metrics["claim_verdicts"]
    if oracle_sensitivity_failures or (
        availability_control.get("complete") and not availability_control.get("pass")
    ):
        claim_verdicts["C-RQ-VALIDATE"] = "not_supported"
    elif not availability_control.get("complete") and claim_verdicts["C-RQ-VALIDATE"] == "supported":
        claim_verdicts["C-RQ-VALIDATE"] = "pending"
    complete_seed_set = len(positions) == len(seeds)
    metrics["registered_seed_set_complete"] = complete_seed_set
    metrics["seeds_run"] = [seeds[index] for index in positions]
    if not complete_seed_set:
        for claim in claim_verdicts:
            claim_verdicts[claim] = cap_partial(claim_verdicts[claim], False)
    core_verdict = (
        "not_supported" if "not_supported" in claim_verdicts.values()
        else "supported" if set(claim_verdicts.values()) == {"supported"}
        else "pending"
    )
    metrics["core_verdict"] = core_verdict
    write_csv_evidence(
        OUTPUT_ROOT / "coverage_matrix.csv",
        ("tier", "operator", "row_type", "document_shape", "condition", "planned_cases",
         "executed_cases", "eligible_cases", "neutral_cases", "neutral_share", "detected_cases",
         "detection_rate",
         "wilson_low", "wilson_high", "class_coverage", "target_fields", "criterion_met"),
        coverage_rows,
    )
    write_evidence(
        OUTPUT_ROOT / "metrics.json", study_id="E-RO3",
        observations={"case_count": len(observations), "condition_count": len(CONDITIONS)},
        metrics=metrics, verdict_value=core_verdict, seeds=seeds,
        limitations=[
            "Synthetic mutation rates are not field error rates.",
            "Semantic equivalence, unit compatibility, and plausible data types remain outside the four-layer claim.",
        ] + ([] if complete_seed_set else [
            f"Partial run: {len(positions)} of {len(seeds)} registered seeds, so no claim is reported above pending.",
        ]),
    )
    return metrics, core_verdict


def main() -> int:
    parser = argparse.ArgumentParser()
    sharding.add_arguments(parser)
    parser.add_argument(
        "--availability-control", action="store_true",
        help="in a divided run, this worker also stops GraphDB for the one unavailability control",
    )
    args = parser.parse_args()
    result = execute(
        seed_indexes=args.seed_indexes, shard_out=args.shard_out, merge_from=args.merge_from,
        availability=True if args.availability_control else None,
    )
    if result is None:
        return 0
    metrics, verdict = result
    print(
        f"RO3 effectiveness: {metrics['detection_cells']} cells, "
        f"{metrics['server_errors_and_timeouts']} server errors, core={verdict}"
    )
    return 1 if verdict == "not_supported" else 0


if __name__ == "__main__":
    from validation.common.run_log import run_logged

    raise SystemExit(run_logged("ro3_validation_effectiveness", main))
