"""Deterministic generators and response normalisation for RO3.

This module is evaluation-only and deliberately does not import production
code.  The catalogue, documents and company graphs are all derived from the
registered inputs so the independent oracle and the deployed pipeline receive
the same stimulus without sharing an implementation.
"""

from __future__ import annotations

import copy
import hashlib
import itertools
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Iterator, Mapping, Sequence

from rdflib import BNode, Graph, Literal, URIRef
from rdflib.namespace import OWL, RDF, RDFS

from validation.common.ro1 import (
    HAS_QUALITY,
    PARTICIPANT_IN,
    OntologyPopulation,
    TemplateCase,
    expected_graph,
)
from validation.common.ro2 import entailed_units


LAYERS = ("completeness", "iri_syntax", "term_existence", "applicability")
CONDITIONS = ("C0", "C1", "C2", "C3", "C4")
ROW_TYPES = ("quality", "activity", "section")
SHAPE_MODEL = {
    "row_type": ("quality", "activity"),
    "document_shape": ("1", "10"),
    "target_field": ("internalUri", "pcaUri", "other"),
    "row_position": ("first", "middle", "last"),
    "class_stratum": ("small", "medium", "large"),
}
INTERNAL_ROOT = "https://company.example.test/ontology/"
ABSENT_ROOT = "https://absent.example.test/ro3/"


class Ro3Error(RuntimeError):
    """Raised when registered RO3 input or evidence is inconsistent."""


@dataclass(frozen=True, order=True)
class ViolationTuple:
    layer: str
    section_id: str
    row_id: str
    field: str
    severity: str

    def key(self) -> str:
        return "|".join((self.layer, self.section_id, self.row_id, self.field, self.severity))

    def as_dict(self) -> dict[str, str]:
        return {
            "layer": self.layer,
            "section_id": self.section_id,
            "row_id": self.row_id,
            "field": self.field,
            "severity": self.severity,
        }


@dataclass(frozen=True)
class FaultOperator:
    id: str
    layer: str
    rows: tuple[str, ...]
    fields: tuple[str, ...]
    severity: str
    mutation: str


def validate_catalogue(data: dict[str, Any]) -> dict[str, Any]:
    """Validate the closed catalogue schema and all independently derived counts."""
    required_top_level = {
        "schema_version", "decision_table", "conditions", "operators",
        "positive_controls", "blind_spots", "boundary_controls", "sampling",
        "interaction_model", "acceptance",
    }
    missing = required_top_level - set(data)
    unknown = set(data) - required_top_level
    if missing or unknown:
        raise Ro3Error(
            f"RO3 catalogue fields differ from the registered schema; "
            f"missing={sorted(missing)}, unknown={sorted(unknown)}"
        )
    operators = data.get("operators")
    if data.get("schema_version") != 1 or not isinstance(operators, list):
        raise Ro3Error("RO3 fault catalogue must be a schema-version 1 object")
    ids = [str(item.get("id", "")) for item in operators]
    if len(ids) != 21 or len(set(ids)) != len(ids) or any(not value for value in ids):
        raise Ro3Error("RO3 catalogue must contain 21 uniquely named operators")
    if set(data.get("conditions", {})) != set(CONDITIONS):
        raise Ro3Error("RO3 catalogue must define exactly C0-C4")
    for item in operators:
        expected_fields = {"id", "layer", "rows", "fields", "severity", "mutation"}
        if set(item) != expected_fields:
            raise Ro3Error(
                f"operator {item.get('id')} fields differ from the registered schema"
            )
        if item.get("layer") not in LAYERS:
            raise Ro3Error(f"unknown layer for {item.get('id')}: {item.get('layer')}")
        if item.get("severity") not in {"warning", "error"}:
            raise Ro3Error(f"unknown severity for {item.get('id')}")
        if not set(item.get("rows", [])).issubset(ROW_TYPES):
            raise Ro3Error(f"unknown row type for {item.get('id')}")
        if not item.get("fields") or not item.get("mutation"):
            raise Ro3Error(f"operator {item.get('id')} has no target field or mutation")
    controls = data.get("positive_controls")
    if not isinstance(controls, list) or len(controls) != 12:
        raise Ro3Error("RO3 catalogue must contain 12 positive controls")
    if any(set(item) != {"id", "silent_layers"} for item in controls):
        raise Ro3Error("positive-control fields differ from the registered schema")
    if len(data.get("blind_spots", [])) != 4 or len(data.get("boundary_controls", [])) != 4:
        raise Ro3Error("RO3 catalogue must contain four blind spots and four boundary controls")
    raw = 1
    for layer in LAYERS:
        raw *= 1 + sum(item["layer"] == layer for item in operators)
    raw -= 1
    combinations = valid_layer_combinations(data)
    pairwise = pairwise_covering_array(SHAPE_MODEL)
    coverage = pairwise_coverage(pairwise, SHAPE_MODEL)
    computed_interaction = {
        "tier_b_raw_combinations_excluding_all_none": raw,
        "tier_b_valid_combinations": len(combinations),
        "tier_b_constraint_exclusions": raw - len(combinations),
        "tier_c_pairwise_rows": len(pairwise),
        "tier_c_required_pairs": coverage["required"],
    }
    if data["interaction_model"] != computed_interaction or coverage["coverage"] != 1.0:
        raise Ro3Error("RO3 interaction counts differ from the independently computed model")
    return data


def load_catalogue(path: Path | str) -> dict[str, Any]:
    return validate_catalogue(json.loads(Path(path).read_text(encoding="utf-8")))


def operators(catalogue: Mapping[str, Any]) -> tuple[FaultOperator, ...]:
    return tuple(
        FaultOperator(
            id=str(item["id"]),
            layer=str(item["layer"]),
            rows=tuple(str(value) for value in item["rows"]),
            fields=tuple(str(value) for value in item["fields"]),
            severity=str(item["severity"]),
            mutation=str(item["mutation"]),
        )
        for item in catalogue["operators"]
    )


def stable_token(*values: object, length: int = 20) -> str:
    material = "\x1f".join(str(value) for value in values).encode("utf-8")
    return hashlib.sha256(material).hexdigest()[:length]


def internal_iri(pca_iri: str, row_type: str) -> str:
    return f"{INTERNAL_ROOT}{row_type}/{stable_token(row_type, pca_iri)}"


def _unit_for(oracle, quality_uri: str) -> dict[str, str]:
    values = sorted(entailed_units(oracle, quality_uri))
    if not values:
        return {"uom": "-", "uomLabel": "", "uomSymbol": ""}
    value = values[0]
    return {"uom": value.uri, "uomLabel": value.label, "uomSymbol": value.symbol}


def clean_document(case: TemplateCase, oracle, *, case_index: int = 0) -> dict[str, Any]:
    """Build one complete mapping document from an administrator template."""
    section_id = f"section-{case.case_id}-{case_index:03d}"
    qualities = []
    for index, term in enumerate(case.qualities):
        qualities.append(
            {
                "id": f"{section_id}-q{index + 1:02d}",
                "pcaName": term.label,
                "pcaUri": term.uri,
                "symbol": "",
                **_unit_for(oracle, term.uri),
                "internalName": f"Company {term.label}",
                "internalUri": internal_iri(term.uri, "quality"),
                "internalUnit": "company-unit",
                "dataType": "xsd:decimal",
                "status": "",
            }
        )
    activities = []
    for index, term in enumerate(case.activities):
        activities.append(
            {
                "id": f"{section_id}-a{index + 1:02d}",
                "pcaName": term.label,
                "pcaUri": term.uri,
                "internalName": f"Company {term.label}",
                "internalUri": internal_iri(term.uri, "activity"),
                "returnType": "xsd:boolean",
                "status": "",
            }
        )
    return {
        "document_id": f"ro3-{case.case_id}-{case_index:03d}",
        "sections": [
            {
                "id": section_id,
                "pcaClass": {"pcaUri": case.class_uri, "pcaName": case.class_label},
                "qualities": qualities,
                "activities": activities,
            }
        ],
    }


def ten_section_document(
    faulty: dict[str, Any], clean_documents: Sequence[dict[str, Any]]
) -> dict[str, Any]:
    """Put a faulty section among nine clean sections with globally unique IDs."""
    result = copy.deepcopy(faulty)
    sections = list(result["sections"])
    for offset, source in enumerate(clean_documents[:9], 1):
        section = copy.deepcopy(source["sections"][0])
        old_id = section["id"]
        section["id"] = f"{old_id}-ctx{offset}"
        for row in section.get("qualities", []) + section.get("activities", []):
            row["id"] = f"{row['id']}-ctx{offset}"
        sections.append(section)
    result["sections"] = sections
    return result


def _target_row(
    document: dict[str, Any], row_type: str, row_index: int = 0
) -> tuple[dict[str, Any], dict[str, Any]]:
    section = document["sections"][0]
    if row_type == "section":
        return section, section
    rows = section["qualities" if row_type == "quality" else "activities"]
    if not rows:
        raise Ro3Error(f"document has no {row_type} row")
    return section, rows[row_index % len(rows)]


def apply_operator(
    document: dict[str, Any],
    operator: FaultOperator,
    row_type: str,
    *,
    population: OntologyPopulation,
    case_index: int = 0,
    row_index: int = 0,
    target_field: str | None = None,
) -> tuple[dict[str, Any], dict[str, str]]:
    """Apply one registered first-order mutation and return its target."""
    if row_type not in operator.rows:
        raise Ro3Error(f"{operator.id} does not apply to {row_type}")
    mutated = copy.deepcopy(document)
    section, row = _target_row(mutated, row_type, row_index)
    field = target_field if target_field in operator.fields else operator.fields[case_index % len(operator.fields)]
    if row_type == "section":
        target = section["pcaClass"]
    else:
        target = row

    mutation = operator.mutation
    if mutation == "empty":
        target[field] = ""
    elif mutation == "clear_internal_fields":
        for name in (("internalName", "internalUri", "internalUnit", "dataType")
                     if row_type == "quality" else ("internalName", "internalUri", "returnType")):
            row[name] = ""
        field = "row"
    elif mutation == "relative_reference":
        target[field] = "relative/no-scheme"
    elif mutation == "forbidden_character":
        characters = (" ", "<", ">", '\"', "{", "}", "|", "\\", "^", "`")
        target[field] = f"https://invalid.example.test/a{characters[case_index % len(characters)]}b"
    elif mutation == "malformed_percent":
        target[field] = "https://invalid.example.test/%G1" if case_index % 2 == 0 else "https://invalid.example.test/%2"
    elif mutation == "invalid_scheme":
        target[field] = "1http://invalid.example.test/x" if case_index % 2 == 0 else "hættps://invalid.example.test/x"
    elif mutation == "private_fragment":
        target[field] = "https://invalid.example.test/path#\ue000"
    elif mutation == "nonnumeric_port":
        target[field] = "https://invalid.example.test:not-a-port/path"
    elif mutation == "malformed_ipv6":
        target[field] = "https://[2001:db8:::1]/path"
    elif mutation in {"absent_internal", "absent_pca", "absent_unit"}:
        target[field] = f"{ABSENT_ROOT}{operator.id.lower()}/{stable_token(case_index, row.get('id', 'section'))}"
    elif mutation == "iri_near_miss":
        current = str(target[field])
        target[field] = current[:-1] + ("0" if current[-1:] != "0" else "1")
    elif mutation == "absent_class":
        target[field] = f"{ABSENT_ROOT}class/{stable_token(section['id'], case_index)}"
    elif mutation == "other_class_term":
        terms = population.qualities if row_type == "quality" else population.activities
        target[field] = next(term.uri for term in terms if term.uri != row.get("pcaUri"))
    elif mutation == "opposite_kind_term":
        terms = population.activities if row_type == "quality" else population.qualities
        target[field] = terms[case_index % len(terms)].uri
    elif mutation == "other_class_internal":
        terms = population.qualities if row_type == "quality" else population.activities
        other = next(term.uri for term in terms if term.uri != row.get("pcaUri"))
        target[field] = internal_iri(other, row_type)
    else:
        raise Ro3Error(f"unknown mutation {mutation!r}")

    return mutated, {
        "section_id": str(section["id"]),
        "row_id": "" if row_type == "section" else str(row["id"]),
        "row_type": row_type,
        "field": field,
    }


def combined_condition_graph(
    cases: Sequence[TemplateCase], condition: str, seed: int
) -> Graph:
    """Build one template-plus-company graph for a seed and C0-C4 condition."""
    if condition not in CONDITIONS:
        raise Ro3Error(f"unknown condition: {condition}")
    graph = Graph()
    for case in cases:
        for triple in expected_graph(case):
            graph.add(triple)

    all_classes = [case.class_uri for case in cases]
    for case_index, case in enumerate(cases):
        wrong_class = all_classes[(case_index + 1) % len(all_classes)]
        for row_type, predicate, terms in (
            ("quality", HAS_QUALITY, case.qualities),
            ("activity", PARTICIPANT_IN, case.activities),
        ):
            for term in terms:
                internal = internal_iri(term.uri, row_type)
                selected = condition != "C0"
                if condition == "C3":
                    selected = int(stable_token(seed, case.class_uri, internal), 16) % 2 == 0
                if not selected:
                    continue
                internal_ref = URIRef(internal)
                graph.add((internal_ref, RDF.type, RDFS.Resource))
                graph.add((internal_ref, RDFS.label, Literal(f"Company {term.label}")))
                if condition == "C2":
                    continue
                restriction = BNode()
                subject = URIRef(wrong_class if condition == "C4" else case.class_uri)
                actual_predicate = (
                    PARTICIPANT_IN if predicate == HAS_QUALITY else HAS_QUALITY
                ) if condition == "C4" and case_index % 2 else predicate
                graph.add((subject, RDFS.subClassOf, restriction))
                graph.add((restriction, RDF.type, OWL.Restriction))
                graph.add((restriction, OWL.onProperty, URIRef(actual_predicate)))
                graph.add((restriction, OWL.someValuesFrom, internal_ref))
    return graph


def write_graph(path: Path | str, graph: Graph) -> Path:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(graph.serialize(format="turtle"), encoding="utf-8")
    return destination


def response_tuples(response: Mapping[str, Any]) -> set[ViolationTuple]:
    result: set[ViolationTuple] = set()
    for layer in LAYERS:
        payload = response.get(layer, {})
        for item in payload.get("violations", []) if isinstance(payload, Mapping) else []:
            result.add(
                ViolationTuple(
                    layer=layer,
                    section_id=str(item.get("section_id") or ""),
                    row_id=str(item.get("row_id") or ""),
                    field=str(item.get("field") or ""),
                    severity=str(item.get("severity") or "error"),
                )
            )
    return result


def recompute_status(
    tuples: Iterable[ViolationTuple], availability: Mapping[str, bool] | None = None
) -> str:
    values = tuple(tuples)
    statuses = {
        layer: ("warning" if layer in {"completeness", "applicability"} else "error")
        for layer in LAYERS
        if any(item.layer == layer for item in values)
    }
    available = {"term_existence": True, "applicability": True, **(availability or {})}
    if "iri_syntax" in statuses or "term_existence" in statuses:
        return "error"
    if not available["term_existence"] or not available["applicability"]:
        return "incomplete"
    if "completeness" in statuses or "applicability" in statuses:
        return "warning"
    return "pass"


def response_availability(response: Mapping[str, Any]) -> dict[str, bool]:
    return {
        layer: bool(response.get(layer, {}).get("available", True))
        for layer in ("term_existence", "applicability")
    }


def valid_layer_combinations(catalogue: Mapping[str, Any]) -> list[tuple[str, ...]]:
    """Enumerate the registered Tier-B space independently of any generator."""
    by_layer = {
        layer: ["NONE"] + [op.id for op in operators(catalogue) if op.layer == layer]
        for layer in LAYERS
    }
    by_id = {operator.id: operator for operator in operators(catalogue)}
    valid: list[tuple[str, ...]] = []
    for combination in itertools.product(*(by_layer[layer] for layer in LAYERS)):
        selected = [value for value in combination if value != "NONE"]
        if not selected:
            continue
        targets = []
        for operator_id in selected:
            operator = by_id[operator_id]
            row_type = "quality" if "quality" in operator.rows else (
                "activity" if "activity" in operator.rows else "section"
            )
            targets.append((operator_id, row_type, operator.fields[0]))
        # At most one fault per field of a row. This also implements the
        # malformed-IRI exclusion only when an existence/applicability fault
        # actually targets that same field, rather than discarding unrelated
        # cross-layer combinations.
        target_keys = [(row_type, field) for _, row_type, field in targets]
        if len(target_keys) != len(set(target_keys)):
            continue
        row_faults = {(row_type, operator_id) for operator_id, row_type, _ in targets if operator_id == "CMP-ROW"}
        if any(
            any(other_row == row_type and other_id != operator_id for other_id, other_row, _ in targets)
            for row_type, operator_id in row_faults
        ):
            continue
        valid.append(tuple(combination))
    return valid


def pairwise_covering_array(parameters: Mapping[str, Sequence[str]]) -> list[dict[str, str]]:
    """Return a deterministic greedy 2-way covering array.

    The checker computes the required pair universe independently and refuses
    to return until every valid pair is present, so generator incompleteness
    cannot certify itself.
    """
    names = tuple(parameters)
    if len(names) < 2 or any(not parameters[name] for name in names):
        raise Ro3Error("pairwise model needs at least two non-empty parameters")
    candidates = [dict(zip(names, values)) for values in itertools.product(*(parameters[name] for name in names))]
    required = {
        (left, row[left], right, row[right])
        for row in candidates
        for left_index, left in enumerate(names)
        for right in names[left_index + 1 :]
    }
    selected: list[dict[str, str]] = []
    uncovered = set(required)
    while uncovered:
        best = max(
            candidates,
            key=lambda row: sum(
                (left, row[left], right, row[right]) in uncovered
                for left_index, left in enumerate(names)
                for right in names[left_index + 1 :]
            ),
        )
        covered = {
            (left, best[left], right, best[right])
            for left_index, left in enumerate(names)
            for right in names[left_index + 1 :]
        }
        if not (covered & uncovered):
            raise Ro3Error("pairwise covering-array generator stalled")
        selected.append(best)
        uncovered -= covered
        candidates.remove(best)
    return selected


def pairwise_coverage(rows: Sequence[Mapping[str, str]], parameters: Mapping[str, Sequence[str]]) -> dict[str, int | float]:
    names = tuple(parameters)
    required = {
        (left, left_value, right, right_value)
        for left_index, left in enumerate(names)
        for right in names[left_index + 1 :]
        for left_value in parameters[left]
        for right_value in parameters[right]
    }
    covered = {
        (left, row[left], right, row[right])
        for row in rows
        for left_index, left in enumerate(names)
        for right in names[left_index + 1 :]
    }
    return {
        "required": len(required),
        "covered": len(required & covered),
        "coverage": len(required & covered) / len(required) if required else 1.0,
    }


def field_layer_matrix() -> list[dict[str, Any]]:
    fields = {
        "section.pcaClass.pcaUri": (False, False, True, True),
        "quality.pcaUri": (False, True, True, True),
        "quality.uom": (False, True, True, False),
        "quality.internalName": (True, False, False, False),
        "quality.internalUri": (True, True, True, True),
        "quality.internalUnit": (True, False, False, False),
        "quality.dataType": (True, False, False, False),
        "activity.pcaUri": (False, True, True, True),
        "activity.internalName": (True, False, False, False),
        "activity.internalUri": (True, True, True, True),
        "activity.returnType": (True, False, False, False),
    }
    return [
        {"field": field, **{layer: covered for layer, covered in zip(LAYERS, values)}}
        for field, values in fields.items()
    ]


def cases_per_cell(catalogue: Mapping[str, Any]) -> int:
    override = os.environ.get("ARROWMAPPER_RO3_CASES_PER_CELL")
    return int(override) if override else int(catalogue["sampling"]["cases_per_cell"])
