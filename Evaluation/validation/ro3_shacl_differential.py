#!/usr/bin/env python3
"""Run the registered SHACL differential over stored RO3 documents."""

from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from rdflib import Graph

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
REPO_ROOT = EVALUATION_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.evidence import write_csv_evidence
from validation.common.ro1 import load_population
from validation.common.ro3 import (
    ViolationTuple,
    document_reductions,
    load_catalogue,
    reduce_to_fixpoint,
    triage_disagreement,
)
from validation.common.ro3_oracle import OracleContext, evaluate_document
from validation.common.ro3_shacl import (
    GraphFacts,
    generated_shapes,
    planted_controls,
    validate_document_shacl,
    write_shapes,
)


OUTPUT_ROOT = PACKAGE_ROOT / "outputs" / "ro3"
CATALOGUE_PATH = PACKAGE_ROOT / "config" / "ro3_fault_catalogue.yaml"
# Decision D4 on the page: a reader of the table sees which layers SHACL checked
# independently and which it checked only as constraint logic over graph facts.
INDEPENDENCE_NOTE = "layers 1-2 independent; layers 3-4 constraint logic over graph-read facts (D4)"
MAX_REDUCED_DISAGREEMENTS = 20
REDUCTION_BUDGET = 150
FIELDS = (
    "case_id", "tier", "operator", "condition", "expected_count", "production_count",
    "shacl_count", "missing_count", "unexpected_count", "tuple_agreement",
    "shacl_matches_production", "conforms", "classification", "failure",
    "independence_note", "sampled_for", "minimal_reproducer", "reduction", "result_excerpt",
)
# Rows whose primary comparison found a disagreement are triaged here too, so
# every disagreement of the primary study has a third verdict. These tiers hold
# registered boundary or control behaviour and are classified elsewhere.
UNTRIAGED_TIERS = {"boundary", "availability_down"}


class CachedFacts(GraphFacts):
    """SPARQL facts, memoised: the same IRI is asked about thousands of times."""

    def __init__(self, graph: Graph) -> None:
        super().__init__(graph)
        self._mentioned: dict[str, bool] = {}
        self._applicable: dict[tuple[str, str, str], bool] = {}

    def mentioned(self, value: str) -> bool:
        if value not in self._mentioned:
            self._mentioned[value] = super().mentioned(value)
        return self._mentioned[value]

    def applicable(self, class_uri: str, value: str, row_type: str) -> bool:
        key = (class_uri, value, row_type)
        if key not in self._applicable:
            self._applicable[key] = super().applicable(class_uri, value, row_type)
        return self._applicable[key]


def _tuples(value: str) -> set[ViolationTuple]:
    return {ViolationTuple(**item) for item in json.loads(value or "[]")}


def _row(
    case_id: str, tier: str, operator: str, condition: str, *, expected: set[ViolationTuple],
    production: set[ViolationTuple] | None, actual: set[ViolationTuple], conforms: bool,
    failure: str, text: str, classification: str,
) -> dict[str, Any]:
    return {
        "case_id": case_id, "tier": tier, "operator": operator, "condition": condition,
        "expected_count": len(expected),
        "production_count": "" if production is None else len(production),
        "shacl_count": len(actual), "missing_count": len(expected - actual),
        "unexpected_count": len(actual - expected),
        "tuple_agreement": not failure and expected == actual,
        "shacl_matches_production": "" if production is None else (not failure and production == actual),
        "conforms": conforms, "classification": classification, "failure": failure,
        "independence_note": INDEPENDENCE_NOTE, "sampled_for": "", "minimal_reproducer": "", "reduction": "",
        "result_excerpt": text.replace("\n", " ")[:300],
    }


def _run_controls(catalogue: dict[str, Any], shapes: Graph) -> list[dict[str, Any]]:
    rows = []
    for control in planted_controls(catalogue):
        facts = CachedFacts(control["graph"])
        try:
            actual, conforms, text = validate_document_shacl(
                control["document"], facts, catalogue, shapes=shapes, meta_shacl=False
            )
            failure = ""
        except Exception as exc:
            actual, conforms, text = set(), False, ""
            failure = f"{type(exc).__name__}: {exc}"
        expected = control["expected"]
        classification = "" if not failure and expected == actual else (
            "engine_failure" if failure else "control_failure"
        )
        rows.append(_row(
            control["id"], "planted_control", control["id"], "control", expected=expected,
            production=None, actual=actual, conforms=conforms, failure=failure, text=text,
            classification=classification,
        ))
    return rows


def assert_pinned_engine() -> str:
    """Refuse to run against a SHACL engine other than the one registered in tools.yaml."""
    import importlib.metadata

    pinned = json.loads((PACKAGE_ROOT / "config" / "tools.yaml").read_text(encoding="utf-8"))
    expected = pinned["python_packages"]["pyshacl"]
    installed = importlib.metadata.version("pyshacl")
    if installed != expected:
        raise RuntimeError(f"pyshacl {installed} is installed but {expected} is registered")
    return installed


def execute() -> list[dict[str, Any]]:
    assert_pinned_engine()
    source = OUTPUT_ROOT / "observations.csv"
    if not source.is_file():
        raise RuntimeError("RO3 observations.csv is required before the SHACL differential")
    catalogue = load_catalogue(CATALOGUE_PATH)
    write_shapes(OUTPUT_ROOT / "artifacts" / "shapes.ttl", catalogue)
    shapes = generated_shapes(catalogue)
    with source.open(encoding="utf-8", newline="") as handle:
        observations = list(csv.DictReader(handle))

    groups: dict[tuple[str, str, str, str], list[dict[str, str]]] = defaultdict(list)
    samples: list[dict[str, str]] = []
    for row in observations:
        if row["tier"] == "clean":
            samples.append(row)
        elif row["tier"] == "single_fault":
            groups[(row["operator"], row["row_type"], row["document_shape"], row["condition"])].append(row)
    limit = int(catalogue["sampling"]["shacl_cases_per_cell_condition"])
    for key in sorted(groups):
        samples.extend(sorted(groups[key], key=lambda row: row["case_id"])[:limit])
    reasons: dict[str, set[str]] = defaultdict(set)
    for row in samples:
        reasons[row["case_id"]].add("sample")
    chosen = {row["case_id"]: row for row in samples}
    for row in observations:
        if (
            row["tier"] not in UNTRIAGED_TIERS and row["condition"] != "ALL"
            and (row["missing_tuples"] != "[]" or row["unexpected_tuples"] != "[]")
        ):
            chosen.setdefault(row["case_id"], row)
            reasons[row["case_id"]].add("primary_disagreement")
    samples = sorted(chosen.values(), key=lambda row: (row["seed"], row["condition"], row["case_id"]))

    _, source_oracle = load_population(REPO_ROOT)
    output = _run_controls(catalogue, shapes)
    shapes_checked = False
    active: tuple[str, str] | None = None
    facts: CachedFacts | None = None
    context: OracleContext | None = None
    reduced = 0

    for row in samples:
        key = (row["seed"], row["condition"])
        if key != active:
            graph_path = OUTPUT_ROOT / "artifacts" / "conditions" / f"{row['seed']}-{row['condition']}.ttl"
            condition_graph = Graph()
            condition_graph.parse(graph_path, format="turtle")
            union = Graph()
            for triple in source_oracle.graph:
                union.add(triple)
            for triple in condition_graph:
                union.add(triple)
            facts = CachedFacts(union)
            context = OracleContext(union)
            active = key
        assert facts is not None and context is not None
        document = json.loads(row["document_json"])
        expected = _tuples(row["expected_tuples"])
        production = _tuples(row["actual_tuples"])
        try:
            actual, conforms, text = validate_document_shacl(
                document, facts, catalogue, shapes=shapes, meta_shacl=not shapes_checked
            )
            shapes_checked = True
            failure = ""
        except Exception as exc:
            actual, conforms, text = set(), False, ""
            failure = f"{type(exc).__name__}: {exc}"
        if failure:
            classification = "engine_failure"
        else:
            classification = triage_disagreement(expected, production, actual)
        record = _row(
            row["case_id"], row["tier"], row["operator"], row["condition"], expected=expected,
            production=production, actual=actual, conforms=conforms, failure=failure, text=text,
            classification=classification,
        )
        record["sampled_for"] = "+".join(sorted(reasons[row["case_id"]]))
        if not failure and actual != expected and reduced < MAX_REDUCED_DISAGREEMENTS:
            def still_disagrees(candidate: dict[str, Any]) -> bool:
                try:
                    found, _, _ = validate_document_shacl(
                        candidate, facts, catalogue, shapes=shapes, meta_shacl=False
                    )
                except Exception:
                    return False
                return found != evaluate_document(candidate, context)["tuples"]

            smallest, summary = reduce_to_fixpoint(
                document, document_reductions(), still_disagrees, max_evaluations=REDUCTION_BUDGET
            )
            record["minimal_reproducer"] = json.dumps(smallest, sort_keys=True, ensure_ascii=False)
            record["reduction"] = json.dumps(summary, sort_keys=True)
            reduced += 1
        output.append(record)

    write_csv_evidence(OUTPUT_ROOT / "shacl_agreement.csv", FIELDS, output)
    return output


def main() -> int:
    rows = execute()
    failures = sum(row["classification"] in {"engine_failure", "control_failure"} for row in rows)
    agreements = sum(bool(row["tuple_agreement"]) for row in rows)
    print(f"RO3 SHACL differential: {agreements}/{len(rows)} exact, {failures} engine or control failures")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
