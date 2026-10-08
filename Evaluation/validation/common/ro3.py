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
from typing import Any, Callable, Iterable, Iterator, Mapping, Sequence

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
    rule: Mapping[str, Any] | None = None


_TIER_B_CACHE: dict[str, tuple[list[tuple[str, ...]], dict[str, int]]] = {}


def validate_catalogue(data: dict[str, Any]) -> dict[str, Any]:
    """Validate the closed catalogue schema and all independently derived counts."""
    required_top_level = {
        "schema_version", "decision_table", "conditions", "operators",
        "positive_controls", "blind_spots", "boundary_controls", "sampling",
        "interaction_model", "acceptance", "required_fields", "iri_generation",
        "policy_exemptions",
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
    if len(ids) != 19 or len(set(ids)) != len(ids) or any(not value for value in ids):
        raise Ro3Error("RO3 catalogue must contain 19 uniquely named operators")
    if set(data.get("conditions", {})) != set(CONDITIONS):
        raise Ro3Error("RO3 catalogue must define exactly C0-C4")
    for item in operators:
        expected_fields = {"id", "layer", "rows", "fields", "severity", "mutation", "rule"}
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
        if not isinstance(item.get("rule"), dict) or not item["rule"]:
            raise Ro3Error(f"operator {item.get('id')} has no registered transformation rule")
    layer_severity: dict[str, str] = {}
    for item in operators:
        if layer_severity.setdefault(item["layer"], item["severity"]) != item["severity"]:
            raise Ro3Error(f"operators of layer {item['layer']} register more than one severity")
    if set(data.get("required_fields", {})) != {"quality", "activity"}:
        raise Ro3Error("RO3 catalogue must register the required fields of quality and activity rows")
    controls = data.get("positive_controls")
    if not isinstance(controls, list) or len(controls) != 12:
        raise Ro3Error("RO3 catalogue must contain 12 positive controls")
    if any(set(item) != {"id", "silent_layers", "rule"} or not item["rule"] for item in controls):
        raise Ro3Error("positive-control fields differ from the registered schema")
    if len(data.get("blind_spots", [])) != 6 or len(data.get("boundary_controls", [])) != 4:
        raise Ro3Error("RO3 catalogue must contain six blind spots and four boundary controls")
    if any(set(item) != {"id", "rule"} or not item["rule"] for item in data["blind_spots"]):
        raise Ro3Error("every blind spot must register its transformation rule")
    if any(
        set(item) != {"id", "behaviours", "rule"} or not item["behaviours"] or not item["rule"]
        for item in data["boundary_controls"]
    ):
        raise Ro3Error("every boundary control must register its expected behaviours and its input")
    iri_generation = data["iri_generation"]
    if iri_generation.get("level_one_alphabet") != "python:string.printable":
        raise Ro3Error("RO3 level-one IRI alphabet must be registered as python:string.printable")
    check_grammar(iri_generation["level_three_grammar"])
    if int(data["sampling"]["class_stride"]) <= 0:
        raise Ro3Error("class_stride must be positive")
    seed_count = int(data["sampling"].get("registered_seed_count", 0))
    cases_per_seed = int(data["sampling"].get("cases_per_seed_per_cell", 0))
    cases_per_cell = int(data["sampling"].get("cases_per_cell", 0))
    if seed_count <= 0 or cases_per_seed <= 0 or cases_per_cell != seed_count * cases_per_seed:
        raise Ro3Error(
            "RO3 sampling must register a positive seed count and per-seed cell count "
            "whose product equals cases_per_cell"
        )
    if int(data["sampling"].get("parallel_workers", 0)) != 5:
        raise Ro3Error("RO3 sampling must register exactly five parallel workers")
    raw = 1
    for layer in LAYERS:
        raw *= 1 + sum(item["layer"] == layer for item in operators)
    raw -= 1
    key = json.dumps(data["operators"], sort_keys=True)
    if key not in _TIER_B_CACHE:
        from validation.common import ro3_model_check

        combinations = valid_layer_combinations(data)
        independent = ro3_model_check.valid_combinations(data)
        if {frozenset(value for value in item if value != "NONE") for item in combinations} != independent:
            raise Ro3Error("the generator's and the independent enumerator's tier B combinations differ")
        by_constraint = tier_b_exclusions_by_constraint(data)
        if by_constraint != ro3_model_check.exclusions_by_constraint(data):
            raise Ro3Error("the generator's and the independent enumerator's exclusions by constraint differ")
        _TIER_B_CACHE[key] = (combinations, by_constraint)
    combinations, by_constraint = _TIER_B_CACHE[key]
    pairwise = pairwise_covering_array(SHAPE_MODEL)
    coverage = pairwise_coverage(pairwise, SHAPE_MODEL)
    computed_interaction = {
        "tier_b_raw_combinations_excluding_all_none": raw,
        "tier_b_valid_combinations": len(combinations),
        "tier_b_constraint_exclusions": raw - len(combinations),
        "tier_b_exclusions_by_constraint": by_constraint,
        "tier_c_pairwise_rows": len(pairwise),
        "tier_c_required_pairs": coverage["required"],
    }
    if data["interaction_model"] != computed_interaction or coverage["coverage"] != 1.0:
        raise Ro3Error("RO3 interaction counts differ from the independently computed model")
    return data


def check_grammar(grammar: Mapping[str, Any]) -> None:
    """Refuse a grammar with an undefined production, an unknown list or a non-positive weight."""
    productions = grammar["productions"]
    if grammar["start"] not in productions:
        raise Ro3Error("the IRI grammar's start symbol has no production")
    for name, alternatives in productions.items():
        if not alternatives or any(float(item["weight"]) <= 0 for item in alternatives):
            raise Ro3Error(f"grammar production {name} needs positive weights")
        for alternative in alternatives:
            for symbol in alternative["symbols"]:
                if symbol.startswith("'"):
                    continue
                if symbol.startswith("@"):
                    if symbol[1:] not in grammar["lists"] or not grammar["lists"][symbol[1:]]:
                        raise Ro3Error(f"grammar list {symbol} is not defined")
                elif symbol.startswith("#"):
                    if int(symbol[1:]) <= 0:
                        raise Ro3Error(f"grammar number {symbol} must be positive")
                elif symbol not in productions:
                    raise Ro3Error(f"grammar symbol {symbol} has no production")


def expand_grammar(grammar: Mapping[str, Any], symbol: str, rng: Any) -> str:
    """Expand a symbol of the registered stochastic grammar with ``rng``.

    A literal is written ``'text``, ``@name`` picks uniformly from a registered
    list, ``#N`` is a random integer below N, and any other symbol is a
    production whose alternatives are chosen by their registered weights.
    """
    if symbol.startswith("'"):
        return symbol[1:]
    if symbol.startswith("@"):
        return str(rng.choice(grammar["lists"][symbol[1:]]))
    if symbol.startswith("#"):
        return str(rng.randrange(int(symbol[1:])))
    alternatives = grammar["productions"][symbol]
    chosen = rng.choices(alternatives, weights=[float(item["weight"]) for item in alternatives])[0]
    return "".join(expand_grammar(grammar, item, rng) for item in chosen["symbols"])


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
            rule=dict(item["rule"]),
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
    if len(clean_documents) < 9:
        raise Ro3Error("a ten-section document needs nine clean context documents")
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


def _single_character_edits(value: str, alphabet: str) -> Iterator[str]:
    """Yield every single-character replacement of ``value``, last position first."""
    for position in range(len(value) - 1, -1, -1):
        for character in alphabet:
            if character != value[position]:
                yield value[:position] + character + value[position + 1 :]


def iri_near_miss(
    current: str, *, alphabet: str, mentioned: Callable[[str], bool], valid: Callable[[str], bool]
) -> str:
    """Return the first single-character edit that is a well-formed IRI the context does not mention.

    PCA identifiers are dense decimal codes, so an arbitrary edit usually lands
    on another real term and the fault would add no violation. Scanning for an
    edit the context does not mention keeps the operator measurable, and failing
    loudly when none exists keeps an unmeasurable case out of the denominator.
    """
    for candidate in _single_character_edits(current, alphabet):
        if valid(candidate) and not mentioned(candidate):
            return candidate
    raise Ro3Error(f"no single-character edit of {current!r} is absent from the repository")


def _pick_unlicensed(
    terms: Sequence[Any], start: int, *, exclude: str, accept: Callable[[Any], bool]
) -> Any:
    for offset in range(len(terms)):
        term = terms[(start + offset) % len(terms)]
        if term.uri != exclude and accept(term):
            return term
    raise Ro3Error("no candidate term satisfies the registered operator rule")


def apply_operator(
    document: dict[str, Any],
    operator: FaultOperator,
    row_type: str,
    *,
    population: OntologyPopulation,
    case_index: int = 0,
    row_index: int = 0,
    target_field: str | None = None,
    mentioned: Callable[[str], bool] | None = None,
    applicable: Callable[[str, str, str], bool] | None = None,
) -> tuple[dict[str, Any], dict[str, str]]:
    """Apply one registered first-order mutation and return its target.

    Every constant comes from the operator's registered ``rule``. The target
    field and the lexical variant are chosen by different digits of
    ``case_index`` so that no variant is tied to one field.
    """
    if row_type not in operator.rows:
        raise Ro3Error(f"{operator.id} does not apply to {row_type}")
    rule = dict(operator.rule or {})
    mutated = copy.deepcopy(document)
    section, row = _target_row(mutated, row_type, row_index)
    field = target_field if target_field in operator.fields else operator.fields[case_index % len(operator.fields)]
    variant = case_index // len(operator.fields)
    target = section["pcaClass"] if row_type == "section" else row
    class_uri = str((section.get("pcaClass") or {}).get("pcaUri", ""))
    is_licensed = applicable or (lambda *_: False)
    registered = {
        term.uri for terms in (population.equipment_classes, population.qualities, population.activities)
        for term in terms
    }
    seen = mentioned or (lambda value: value in registered)

    mutation = operator.mutation
    if mutation == "empty":
        target[field] = str(rule["set"])
    elif mutation == "clear_internal_fields":
        for name in rule["clear"][row_type]:
            row[name] = ""
        field = "row"
    elif mutation in {"relative_reference", "private_fragment", "nonnumeric_port", "malformed_ipv6"}:
        target[field] = str(rule["value"])
    elif mutation == "forbidden_character":
        characters = rule["characters"]
        target[field] = str(rule["template"]).replace("{c}", characters[variant % len(characters)])
    elif mutation in {"malformed_percent", "invalid_scheme"}:
        values = rule["values"]
        target[field] = str(values[variant % len(values)])
    elif mutation in {"absent_internal", "absent_pca", "absent_unit"}:
        target[field] = f"{rule['root']}{rule['segment']}/{stable_token(case_index, row.get('id', 'section'))}"
    elif mutation == "iri_near_miss":
        from validation.common.ro3_oracle import is_rfc3987_iri

        target[field] = iri_near_miss(
            str(target[field]), alphabet=str(rule["alphabet"]), mentioned=seen, valid=is_rfc3987_iri
        )
    elif mutation == "absent_class":
        target[field] = f"{rule['root']}{rule['segment']}/{stable_token(section['id'], case_index)}"
    elif mutation == "other_class_term":
        terms = population.qualities if row_type == "quality" else population.activities
        chosen = _pick_unlicensed(
            terms, case_index, exclude=str(row.get("pcaUri")),
            accept=lambda term: not is_licensed(class_uri, term.uri, row_type),
        )
        target[field] = chosen.uri
    elif mutation == "opposite_kind_term":
        terms = population.activities if row_type == "quality" else population.qualities
        target[field] = terms[case_index % len(terms)].uri
    elif mutation == "other_class_internal":
        terms = population.qualities if row_type == "quality" else population.activities
        chosen = _pick_unlicensed(
            terms, case_index, exclude=str(row.get("pcaUri")),
            accept=lambda term: not is_licensed(class_uri, internal_iri(term.uri, row_type), row_type),
        )
        target[field] = internal_iri(chosen.uri, row_type)
    else:
        raise Ro3Error(f"unknown mutation {mutation!r}")

    return mutated, {
        "section_id": str(section["id"]),
        "row_id": "" if row_type == "section" else str(row["id"]),
        "row_type": row_type,
        "field": field,
    }


def wrong_class_for(
    case: TemplateCase, classes: Sequence[str], start: int,
    superclasses: Callable[[str], Iterable[Any]] | None,
) -> str:
    """Choose the next class in order that cannot license the case's own terms.

    A restriction on a superclass is inherited by the case's class, so a
    superclass is not a wrong class: choosing one would leave the term licensed
    and turn a conflict into a clean document.
    """
    inherited = {str(item) for item in superclasses(case.class_uri)} if superclasses else set()
    inherited.add(case.class_uri)
    for offset in range(len(classes)):
        candidate = classes[(start + offset) % len(classes)]
        if candidate not in inherited:
            return candidate
    if len(classes) == 1:  # a one-class toy graph has no other class to choose
        return classes[0]
    raise Ro3Error(f"no class other than {case.class_uri} and its superclasses exists")


def _restriction_nodes(graph: Graph, subject: URIRef, predicate: str, filler: str) -> list[Any]:
    """Restriction nodes hanging off ``subject`` with the given property and filler."""
    return [
        node for node in graph.objects(subject, RDFS.subClassOf)
        if (node, RDF.type, OWL.Restriction) in graph
        and (node, OWL.onProperty, URIRef(predicate)) in graph
        and (node, OWL.someValuesFrom, URIRef(filler)) in graph
    ]


def combined_condition_graph(
    cases: Sequence[TemplateCase], condition: str, seed: int, *, template: Graph | None = None,
    superclasses: Callable[[str], Iterable[Any]] | None = None,
) -> Graph:
    """The seed's administrator template as it stands installed under a C0-C4 condition.

    Layers 3 and 4 read PCA terms only, and the one thing that makes a PCA term
    applicable to a class is the template's ``someValuesFrom`` restriction, so the
    five conditions vary which of those restrictions are installed:

    * C0 -- no module installed: no restriction exists, so nothing is licensed.
    * C1 -- the complete template: every selected (class, term) pair is licensed.
    * C2 -- the module is installed but holds no restriction: terms are declared,
      none is licensed.
    * C3 -- a seeded half of the restrictions: the other half is missing.
    * C4 -- every restriction is moved to the wrong class, put under the wrong
      property, or both, cycling through the three conflicts by class.

    ``template`` is the module the application actually generated, so the oracle's
    reference graph is what was installed and never the evaluation's model of it.
    Without it, the evaluation's own expected graph for each case stands in.
    """
    if condition not in CONDITIONS:
        raise Ro3Error(f"unknown condition: {condition}")
    if template is None:
        template = Graph()
        for case in cases:
            for triple in expected_graph(case):
                template.add(triple)
    if condition == "C0":
        return Graph()
    graph = Graph()
    for triple in template:
        graph.add(triple)
    if condition == "C1":
        return graph

    all_classes = [case.class_uri for case in cases]
    for case_index, case in enumerate(cases):
        wrong_class = wrong_class_for(case, all_classes, case_index + 1, superclasses)
        # C4 cycles three conflicts: the right property on the wrong class, the
        # wrong property on the right class, and both wrong.
        conflict = case_index % 3
        owner = URIRef(case.class_uri)
        for predicate, terms in ((HAS_QUALITY, case.qualities), (PARTICIPANT_IN, case.activities)):
            for term in terms:
                for node in _restriction_nodes(graph, owner, predicate, term.uri):
                    if condition == "C4":
                        wrong_target = conflict in (0, 2)
                        wrong_property = conflict in (1, 2)
                        if wrong_target:
                            graph.remove((owner, RDFS.subClassOf, node))
                            graph.add((URIRef(wrong_class), RDFS.subClassOf, node))
                        if wrong_property:
                            graph.remove((node, OWL.onProperty, URIRef(predicate)))
                            graph.add((node, OWL.onProperty, URIRef(
                                PARTICIPANT_IN if predicate == HAS_QUALITY else HAS_QUALITY
                            )))
                        continue
                    if condition == "C3" and int(stable_token(seed, case.class_uri, term.uri), 16) % 2 == 0:
                        continue
                    # C2, and the unselected half of C3: the restriction is not installed.
                    graph.remove((owner, RDFS.subClassOf, node))
                    graph.remove((node, None, None))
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


ROW_FIELDS: dict[str, tuple[str, ...]] = {
    "quality": ("internalName", "internalUri", "internalUnit", "dataType", "pcaUri", "uom", "row"),
    "activity": ("internalName", "internalUri", "returnType", "pcaUri", "row"),
    "section": ("pcaUri",),
}
TIER_B_CONSTRAINTS = ("c1", "c2", "c3", "c4")
GRAPH_LAYERS = ("term_existence", "applicability")


def target_options(operator: FaultOperator) -> list[tuple[str, str]]:
    """Every (row type, field) an operator could be placed on, before constraint c4."""
    return [
        (row_type, field)
        for row_type in ROW_TYPES
        for field in operator.fields
        if field in ROW_FIELDS[row_type]
    ]


def violated_constraints(placed: Sequence[tuple[FaultOperator, str, str]]) -> set[str]:
    """Name the registered tier B constraints a full set of placements breaks."""
    broken: set[str] = set()
    for operator, row_type, _ in placed:
        if row_type not in operator.rows:
            broken.add("c4")
    for (left, left_row, left_field), (right, right_row, right_field) in itertools.combinations(placed, 2):
        same_row = left_row == right_row
        if same_row and left_field == right_field:
            broken.add("c1")
            if "iri_syntax" in (left.layer, right.layer) and (
                left.layer in GRAPH_LAYERS or right.layer in GRAPH_LAYERS
            ):
                broken.add("c2")
        if same_row and "row" in (left_field, right_field):
            broken.add("c3")
    return broken


def feasible_placements(
    selected: Sequence[FaultOperator], dropped: Iterable[str] = ()
) -> list[dict[str, tuple[str, str]]]:
    """List every placement of the selected operators that satisfies the active constraints."""
    ignored = set(dropped)
    placements = []
    for choice in itertools.product(*(target_options(operator) for operator in selected)):
        placed = [(operator, row, field) for operator, (row, field) in zip(selected, choice)]
        if not (violated_constraints(placed) - ignored):
            placements.append({operator.id: target for operator, target in zip(selected, choice)})
    return placements


def _combination_space(catalogue: Mapping[str, Any]) -> Iterator[tuple[tuple[str, ...], list[FaultOperator]]]:
    by_layer = {
        layer: ["NONE"] + [op.id for op in operators(catalogue) if op.layer == layer]
        for layer in LAYERS
    }
    by_id = {operator.id: operator for operator in operators(catalogue)}
    for combination in itertools.product(*(by_layer[layer] for layer in LAYERS)):
        selected = [by_id[value] for value in combination if value != "NONE"]
        if selected:
            yield tuple(combination), selected


def valid_layer_combinations(catalogue: Mapping[str, Any]) -> list[tuple[str, ...]]:
    """Enumerate the registered tier B space: combinations some placement makes valid."""
    return [
        combination for combination, selected in _combination_space(catalogue)
        if feasible_placements(selected)
    ]


def tier_b_exclusions_by_constraint(catalogue: Mapping[str, Any]) -> dict[str, int]:
    """Count the combinations each constraint alone excludes (valid once it is dropped)."""
    valid = set(valid_layer_combinations(catalogue))
    return {
        name: sum(
            1 for combination, selected in _combination_space(catalogue)
            if combination not in valid and feasible_placements(selected, [name])
        )
        for name in TIER_B_CONSTRAINTS
    }


def layer_combination_targets(
    catalogue: Mapping[str, Any], combination: Sequence[str], rotation: int = 0
) -> dict[str, tuple[str, str]]:
    """Choose a placement for a valid combination, cycling through its feasible ones by ``rotation``."""
    by_id = {operator.id: operator for operator in operators(catalogue)}
    selected = [by_id[value] for value in combination if value != "NONE"]
    placements = feasible_placements(selected)
    if not placements:
        raise Ro3Error(f"combination {tuple(combination)} has no valid placement")
    return placements[rotation % len(placements)]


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
    """Which layers examine which fields, derived from the oracle's field tables.

    Completeness reads the registered required-field table, layer 2 and layer 3
    read the IRI-valued fields, and layer 4 reads the two licensing fields plus
    the section class. The matrix is computed from those tables, not written
    out, so it cannot drift from what the oracle examines.
    """
    from validation.common.ro3_oracle import (
        APPLICABILITY_FIELDS, EXISTENCE_FIELDS, IRI_FIELDS, REQUIRED_FIELDS,
    )

    rows: list[dict[str, Any]] = [{
        "field": "section.pcaClass.pcaUri",
        "completeness": False, "iri_syntax": False, "term_existence": True, "applicability": False,
    }]
    # Layer 4 examines each row's licensing fields against the section's class,
    # so the section class itself is the one field it reads from the section.
    rows[0]["applicability"] = True
    for kind in ("quality", "activity"):
        names = sorted(
            set(REQUIRED_FIELDS[kind]) | set(IRI_FIELDS[kind]) | set(EXISTENCE_FIELDS[kind])
            | set(APPLICABILITY_FIELDS[kind])
        )
        for name in names:
            rows.append({
                "field": f"{kind}.{name}",
                "completeness": name in REQUIRED_FIELDS[kind],
                "iri_syntax": name in IRI_FIELDS[kind],
                "term_existence": name in EXISTENCE_FIELDS[kind],
                "applicability": name in APPLICABILITY_FIELDS[kind],
            })
    return rows


def cases_per_cell(catalogue: Mapping[str, Any]) -> int:
    override = os.environ.get("ARROWMAPPER_RO3_CASES_PER_CELL")
    return int(override) if override else int(catalogue["sampling"]["cases_per_cell"])


def layer_severity_map(catalogue: Mapping[str, Any]) -> dict[str, str]:
    """Return the one severity each layer registers, as the catalogue states it."""
    return {str(item["layer"]): str(item["severity"]) for item in catalogue["operators"]}


def triage_disagreement(oracle: Any, production: Any, third: Any) -> str:
    """Attribute a disagreement among three independent verdicts.

    The four registered categories follow the one verdict that stands apart.
    Production alone departing is a production defect; the third system alone
    departing is an encoding difference; the oracle alone departing is an oracle
    defect, because two independently built systems agree against it; and three
    different answers cannot be attributed, so they are a policy question for a
    person to decide. Agreement returns an empty string.
    """
    if oracle == production == third:
        return ""
    if oracle == third != production:
        return "production_defect"
    if oracle == production != third:
        return "shacl_encoding_difference"
    if production == third != oracle:
        return "oracle_defect"
    return "unregistered_policy_question"


def reduce_to_fixpoint(
    subject: Any,
    transformations: Sequence[Callable[[Any], Iterator[Any]]],
    still_disagrees: Callable[[Any], bool],
    *,
    max_evaluations: int = 400,
) -> tuple[Any, dict[str, Any]]:
    """Shrink ``subject`` while the disagreement survives.

    Each transformation proposes smaller candidates. A candidate is kept when
    the disagreement still holds and backed out otherwise, and the set of
    transformations is cycled until a whole pass changes nothing. The budget
    bounds the re-runs, and the result says whether the fixpoint was reached.
    """
    evaluations = accepted = 0
    changed = True
    exhausted = False
    while changed and not exhausted:
        changed = False
        for transformation in transformations:
            progressed = True
            while progressed and not exhausted:
                progressed = False
                for candidate in transformation(subject):
                    if evaluations >= max_evaluations:
                        exhausted = True
                        break
                    evaluations += 1
                    if still_disagrees(candidate):
                        subject = candidate
                        accepted += 1
                        progressed = changed = True
                        break
    return subject, {"evaluations": evaluations, "accepted": accepted, "fixpoint": not exhausted}


def string_reductions() -> tuple[Callable[[str], Iterator[str]], ...]:
    """Transformations for a lexical value: drop chunks, drop a character, simplify one."""

    def drop_chunks(value: str) -> Iterator[str]:
        size = len(value) // 2
        while size >= 1:
            for start in range(0, len(value), size):
                yield value[:start] + value[start + size :]
            size //= 2

    def drop_character(value: str) -> Iterator[str]:
        for position in range(len(value)):
            yield value[:position] + value[position + 1 :]

    def simplify_character(value: str) -> Iterator[str]:
        for position, character in enumerate(value):
            if character != "a":
                yield value[:position] + "a" + value[position + 1 :]

    return drop_chunks, drop_character, simplify_character


def document_reductions() -> tuple[Callable[[dict[str, Any]], Iterator[dict[str, Any]]], ...]:
    """Transformations for a document: delete a section, delete a row, shorten a field value."""

    def delete_section(document: dict[str, Any]) -> Iterator[dict[str, Any]]:
        sections = document.get("sections", [])
        for index in range(len(sections)):
            if len(sections) > 1:
                candidate = copy.deepcopy(document)
                del candidate["sections"][index]
                yield candidate

    def delete_row(document: dict[str, Any]) -> Iterator[dict[str, Any]]:
        for s_index, section in enumerate(document.get("sections", [])):
            for plural in ("qualities", "activities"):
                for r_index in range(len(section.get(plural, []))):
                    candidate = copy.deepcopy(document)
                    del candidate["sections"][s_index][plural][r_index]
                    yield candidate

    def shorten_value(document: dict[str, Any]) -> Iterator[dict[str, Any]]:
        shortest = {"internalUri": "a:b", "pcaUri": "a:b", "uom": "a:b"}
        for s_index, section in enumerate(document.get("sections", [])):
            for plural in ("qualities", "activities"):
                for r_index, row in enumerate(section.get(plural, [])):
                    for field, value in row.items():
                        if field == "id" or not isinstance(value, str) or not value:
                            continue
                        replacement = shortest.get(field, "x")
                        if value != replacement:
                            candidate = copy.deepcopy(document)
                            candidate["sections"][s_index][plural][r_index][field] = replacement
                            yield candidate

    return delete_section, delete_row, shorten_value


def seed_set_complete(output_root: "Path | str") -> bool:
    """Whether ``observations.csv`` was produced over every registered seed.

    A run limited to some seeds (ARROWMAPPER_SEED_INDEXES) writes the same files as a full one, so the
    studies that read them ask this before reporting more than ``pending``. Evidence written before the
    key existed counts as complete.
    """
    import json
    from pathlib import Path as _Path

    path = _Path(output_root) / "metrics.json"
    if not path.is_file():
        return True
    return bool((json.loads(path.read_text(encoding="utf-8")).get("metrics") or {}).get("registered_seed_set_complete", True))


def cap_partial(verdict: str, complete: bool) -> str:
    """A verdict that rests on part of the registered design can be no better than pending."""
    return "pending" if not complete and verdict in {"supported", "partially_supported"} else verdict
