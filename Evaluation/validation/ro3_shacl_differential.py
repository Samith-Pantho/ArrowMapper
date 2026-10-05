#!/usr/bin/env python3
"""Run the registered SHACL differential over stored RO3 documents."""

from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.evidence import write_csv_evidence
from validation.common.ro3 import ViolationTuple, load_catalogue
from validation.common.ro3_shacl import validate_document_shacl, write_shapes


OUTPUT_ROOT = PACKAGE_ROOT / "outputs" / "ro3"
CATALOGUE_PATH = PACKAGE_ROOT / "config" / "ro3_fault_catalogue.yaml"


class MaterializedContext:
    """Reference facts materialised from the primary oracle's frozen tuples."""

    def __init__(self, document: dict[str, Any], expected: set[ViolationTuple]) -> None:
        self.document = document
        self.expected = expected
        self.missing_locations = {
            (item.section_id, item.row_id, item.field)
            for item in expected if item.layer == "term_existence"
        }
        self.invalid_locations = {
            (item.section_id, item.row_id, item.field)
            for item in expected if item.layer == "applicability"
        }

    def _locations(
        self, value: str, fields: tuple[str, ...], *, class_uri: str | None = None,
        row_type: str | None = None,
    ):
        for section in self.document.get("sections", []):
            sid = str(section.get("id", ""))
            section_class = str((section.get("pcaClass") or {}).get("pcaUri", ""))
            if class_uri is not None and section_class != class_uri:
                continue
            if "pcaUri" in fields and str((section.get("pcaClass") or {}).get("pcaUri", "")) == value:
                yield sid, "", "pcaUri"
            for kind, plural in (("quality", "qualities"), ("activity", "activities")):
                if row_type is not None and kind != row_type:
                    continue
                for row in section.get(plural, []):
                    for field in fields:
                        if str(row.get(field, "")) == value:
                            yield sid, str(row.get("id", "")), field

    def mentioned(self, value: str) -> bool:
        locations = list(self._locations(value, ("pcaUri", "uom", "internalUri")))
        return bool(locations) and not any(location in self.missing_locations for location in locations)

    def applicable(self, class_uri: str, value: str, row_type: str) -> bool:
        locations = list(self._locations(
            value, ("pcaUri", "internalUri"), class_uri=class_uri, row_type=row_type
        ))
        return bool(locations) and not any(location in self.invalid_locations for location in locations)


def _tuples(value: str) -> set[ViolationTuple]:
    return {ViolationTuple(**item) for item in json.loads(value or "[]")}


def execute() -> list[dict[str, Any]]:
    source = OUTPUT_ROOT / "observations.csv"
    if not source.is_file():
        raise RuntimeError("RO3 observations.csv is required before the SHACL differential")
    catalogue = load_catalogue(CATALOGUE_PATH)
    write_shapes(OUTPUT_ROOT / "artifacts" / "shapes.ttl", catalogue)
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

    output = []
    for row in samples:
        document = json.loads(row["document_json"])
        expected = _tuples(row["expected_tuples"])
        context = MaterializedContext(document, expected)
        try:
            actual, conforms, text = validate_document_shacl(document, context, catalogue)
            failure = ""
        except Exception as exc:
            actual, conforms, text = set(), False, ""
            failure = f"{type(exc).__name__}: {exc}"
        output.append({
            "case_id": row["case_id"], "tier": row["tier"], "operator": row["operator"],
            "condition": row["condition"], "expected_count": len(expected), "shacl_count": len(actual),
            "missing_count": len(expected - actual), "unexpected_count": len(actual - expected),
            "tuple_agreement": expected == actual, "conforms": conforms,
            "classification": "" if expected == actual else (
                "engine_failure" if failure else "shacl_encoding_difference"
            ),
            "failure": failure, "result_excerpt": text.replace("\n", " ")[:300],
        })

    planted_control = any(
        row["operator"] == "CMP-DTYPE" and int(row["shacl_count"]) > 0 and not row["failure"]
        for row in output
    )
    if not planted_control:
        output.append({
            "case_id": "CONTROL-PLANTED-CMP-DTYPE", "tier": "control",
            "operator": "CMP-DTYPE", "condition": "all", "expected_count": 1,
            "shacl_count": 0, "missing_count": 1, "unexpected_count": 0,
            "tuple_agreement": False, "conforms": False,
            "classification": "engine_failure", "failure": "planted SHACL fault was not detected",
            "result_excerpt": "",
        })

    write_csv_evidence(
        OUTPUT_ROOT / "shacl_agreement.csv",
        ("case_id", "tier", "operator", "condition", "expected_count", "shacl_count",
         "missing_count", "unexpected_count", "tuple_agreement", "conforms", "classification",
         "failure", "result_excerpt"),
        output,
    )
    return output


def main() -> int:
    rows = execute()
    failures = sum(bool(row["failure"]) for row in rows)
    agreements = sum(bool(row["tuple_agreement"]) for row in rows)
    print(f"RO3 SHACL differential: {agreements}/{len(rows)} exact, {failures} engine failures")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
