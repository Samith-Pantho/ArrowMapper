"""Shared, evaluation-only primitives for the RO1 ontology-builder study.

This module deliberately does not import ArrowMapper production code.  Expected
graphs are derived independently from the registered inputs and pinned source
ontologies so agreement with the application is meaningful evidence.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable, Sequence

try:
    from rdflib import BNode, Graph, URIRef
    from rdflib.compare import isomorphic
    from rdflib.namespace import OWL, RDF, RDFS
except ImportError as exc:  # pragma: no cover - exercised by environment guard
    BNode = Graph = URIRef = None  # type: ignore[assignment]
    OWL = RDF = RDFS = None  # type: ignore[assignment]
    _RDFLIB_IMPORT_ERROR = exc
else:
    _RDFLIB_IMPORT_ERROR = None

from validation.common.generators import SeedBook, shuffled
from validation.common.rdl_oracle import DEFAULT_SOURCE_PATHS, RdlOracle, graph_digest


LIS = "http://rds.posccaesar.org/ontology/lis14/rdl/"
PCA_RDL = "http://rds.posccaesar.org/ontology/plm/rdl/"
EQUIPMENT_ROOT = f"{LIS}InanimatePhysicalObject"
QUALITY_ROOT = f"{LIS}PhysicalQuantity"
ACTIVITY_ROOT = f"{LIS}Activity"
HAS_QUALITY = f"{LIS}hasQuality"
PARTICIPANT_IN = f"{LIS}participantIn"
EXPECTED_POPULATION = {"equipment_classes": 234, "qualities": 144, "activities": 42}
SAFE_CASE_ID = re.compile(r"^[a-z0-9][a-z0-9_.-]*$")


class Ro1Error(RuntimeError):
    """Raised when an RO1 input or observation cannot be evaluated safely."""


def require_rdflib() -> None:
    if _RDFLIB_IMPORT_ERROR is not None:
        raise Ro1Error("rdflib is required for the RO1 ontology evaluation") from _RDFLIB_IMPORT_ERROR


@dataclass(frozen=True)
class OntologyTerm:
    uri: str
    label: str


@dataclass(frozen=True)
class OntologyPopulation:
    equipment_classes: tuple[OntologyTerm, ...]
    qualities: tuple[OntologyTerm, ...]
    activities: tuple[OntologyTerm, ...]
    source_paths: tuple[str, ...]

    @property
    def counts(self) -> dict[str, int]:
        return {
            "equipment_classes": len(self.equipment_classes),
            "qualities": len(self.qualities),
            "activities": len(self.activities),
        }

    def assert_registered_counts(self) -> None:
        if self.counts != EXPECTED_POPULATION:
            raise Ro1Error(
                f"pinned ontology population changed: expected {EXPECTED_POPULATION}, got {self.counts}"
            )


@dataclass(frozen=True)
class TemplateCase:
    case_id: str
    seed: int
    class_uri: str
    class_label: str
    qualities: tuple[OntologyTerm, ...]
    activities: tuple[OntologyTerm, ...]

    def as_api_mapping(self) -> dict[str, Any]:
        return {
            "classUri": self.class_uri,
            "classLabel": self.class_label,
            "qualities": [asdict(term) for term in self.qualities],
            "activities": [asdict(term) for term in self.activities],
        }

    def as_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["qualities"] = [asdict(term) for term in self.qualities]
        result["activities"] = [asdict(term) for term in self.activities]
        return result


def load_population(repo_root: Path | str) -> tuple[OntologyPopulation, RdlOracle]:
    """Load the pinned files and derive the three builder catalogues independently."""
    require_rdflib()
    root = Path(repo_root).resolve()
    paths = tuple((root / relative).resolve() for relative in DEFAULT_SOURCE_PATHS)
    oracle = RdlOracle.from_files(paths)

    def terms(root_uri: str) -> tuple[OntologyTerm, ...]:
        values = []
        for uri in sorted(oracle.transitive_subclasses(root_uri)):
            # IDO is loaded for the separate reasoning closure but is not part
            # of the deployed PCA catalogue evaluated exhaustively here.
            if not uri.startswith(PCA_RDL):
                continue
            label = oracle.preferred_label(uri)
            if label is not None:
                values.append(OntologyTerm(uri=uri, label=label))
        return tuple(values)

    population = OntologyPopulation(
        equipment_classes=terms(EQUIPMENT_ROOT),
        qualities=terms(QUALITY_ROOT),
        activities=terms(ACTIVITY_ROOT),
        source_paths=tuple(str(path.relative_to(root)).replace(os.sep, "/") for path in paths),
    )
    return population, oracle


FILLER_STRIDE = 5
"""Step between consecutive classes' filler start positions.

Coprime with both catalogue sizes (144 qualities, 42 activities), so the start
position cycles through every slot rather than every nth one. With more equipment
classes than catalogue entries, every filler is therefore the start of some
class's selection, which makes per-seed coverage of both catalogues complete by
construction -- independent of the per-class filler count and of the shuffle.
``test_registered_case_coverage`` asserts the coprimality rather than trusting it.
"""


def build_registered_cases(population: OntologyPopulation, seeds: Sequence[int]) -> list[TemplateCase]:
    """Create all class/seed cases, covering both filler catalogues in every seed."""
    if not seeds:
        raise Ro1Error("at least one RO1 seed is required")
    if not population.equipment_classes or not population.qualities or not population.activities:
        raise Ro1Error("the ontology population is empty")

    cases: list[TemplateCase] = []
    for seed_index, seed in enumerate(seeds):
        qualities = shuffled(population.qualities, seed)
        activities = shuffled(population.activities, seed ^ 0x5A5A5A5A)
        for class_index, equipment in enumerate(population.equipment_classes):
            quality_count = 1 + ((class_index + seed_index) % 3)
            activity_count = 1 + ((class_index + seed_index) % 2)
            quality_start = (class_index * FILLER_STRIDE + seed_index) % len(qualities)
            activity_start = (class_index * FILLER_STRIDE + seed_index) % len(activities)
            selected_qualities = tuple(
                qualities[(quality_start + offset) % len(qualities)]
                for offset in range(quality_count)
            )
            selected_activities = tuple(
                activities[(activity_start + offset) % len(activities)]
                for offset in range(activity_count)
            )
            case_id = f"s{seed_index + 1:02d}-c{class_index + 1:03d}"
            cases.append(
                TemplateCase(
                    case_id=case_id,
                    seed=seed,
                    class_uri=equipment.uri,
                    class_label=equipment.label,
                    qualities=selected_qualities,
                    activities=selected_activities,
                )
            )
    return cases


def expected_restrictions(case: TemplateCase) -> set[tuple[str, str]]:
    return {
        *((HAS_QUALITY, term.uri) for term in case.qualities),
        *((PARTICIPANT_IN, term.uri) for term in case.activities),
    }


def expected_graph(case: TemplateCase) -> "Graph":
    require_rdflib()
    graph = Graph()
    subject = URIRef(case.class_uri)
    for property_uri, filler_uri in sorted(expected_restrictions(case)):
        restriction = BNode()
        graph.add((subject, RDFS.subClassOf, restriction))
        graph.add((restriction, RDF.type, OWL.Restriction))
        graph.add((restriction, OWL.onProperty, URIRef(property_uri)))
        graph.add((restriction, OWL.someValuesFrom, URIRef(filler_uri)))
    return graph


def parse_turtle(data: bytes | str) -> "Graph":
    require_rdflib()
    graph = Graph()
    text = data.decode("utf-8") if isinstance(data, bytes) else data
    graph.parse(data=text, format="turtle")
    return graph


def graph_restrictions(graph: "Graph", class_uri: str) -> set[tuple[str, str]]:
    results: set[tuple[str, str]] = set()
    subject = URIRef(class_uri)
    for restriction in graph.objects(subject, RDFS.subClassOf):
        if (restriction, RDF.type, OWL.Restriction) not in graph:
            continue
        properties = list(graph.objects(restriction, OWL.onProperty))
        fillers = list(graph.objects(restriction, OWL.someValuesFrom))
        results.update((str(prop), str(filler)) for prop in properties for filler in fillers)
    return results


def inherited_source_restrictions(oracle: RdlOracle, class_uri: str) -> set[tuple[str, str]]:
    """Return restrictions on a class and its named RDFS superclasses.

    GraphDB's OWL 2 RL repository can expose subclass-entitled restrictions to
    the existing API.  This independent traversal supplies the expected source
    part of that union without asking GraphDB or importing application queries.
    """
    require_rdflib()
    pending = [URIRef(class_uri)]
    visited: set[Any] = set()
    restrictions: set[tuple[str, str]] = set()
    while pending:
        current = pending.pop()
        if current in visited:
            continue
        visited.add(current)
        restrictions.update(oracle.restrictions(str(current)))
        for parent in oracle.graph.objects(current, RDFS.subClassOf):
            if isinstance(parent, URIRef) and parent not in visited:
                pending.append(parent)
    return restrictions


def structural_violations(
    graph: "Graph",
    *,
    equipment_uris: set[str],
    quality_uris: set[str],
    activity_uris: set[str],
) -> list[dict[str, str]]:
    """Return violations of the exact four-triple restriction shape used by RO1."""
    violations: list[dict[str, str]] = []
    seen_restrictions: set[Any] = set()

    for subject, _, restriction in graph.triples((None, RDFS.subClassOf, None)):
        seen_restrictions.add(restriction)
        if not isinstance(subject, URIRef) or str(subject) not in equipment_uris:
            violations.append({"type": "subject_signature", "resource": str(subject)})
        if not isinstance(restriction, BNode):
            violations.append({"type": "restriction_not_blank_node", "resource": str(restriction)})
        if (restriction, RDF.type, OWL.Restriction) not in graph:
            violations.append({"type": "missing_restriction_type", "resource": str(restriction)})
        properties = list(graph.objects(restriction, OWL.onProperty))
        fillers = list(graph.objects(restriction, OWL.someValuesFrom))
        all_values = list(graph.objects(restriction, OWL.allValuesFrom))
        if len(properties) != 1:
            violations.append({"type": "on_property_cardinality", "resource": str(restriction)})
        if len(fillers) != 1:
            if not fillers and len(all_values) == 1:
                # The registered grammar requires owl:someValuesFrom; a
                # restriction asserting owl:allValuesFrom instead is the
                # specific wrong-quantifier defect OOPS! catalogues as P14
                # (Misusing owl:allValuesFrom), not a plain missing filler.
                violations.append({"type": "wrong_quantifier", "resource": str(restriction)})
            else:
                violations.append({"type": "filler_cardinality", "resource": str(restriction)})
        if len(properties) == 1 and len(fillers) == 1:
            prop, filler = str(properties[0]), str(fillers[0])
            valid = (
                (prop == HAS_QUALITY and filler in quality_uris)
                or (prop == PARTICIPANT_IN and filler in activity_uris)
            )
            if not valid:
                violations.append(
                    {"type": "predicate_filler_signature", "resource": str(restriction)}
                )

    for restriction in graph.subjects(RDF.type, OWL.Restriction):
        if restriction not in seen_restrictions:
            violations.append({"type": "orphan_restriction", "resource": str(restriction)})

    allowed_predicates = {RDFS.subClassOf, RDF.type, OWL.onProperty, OWL.someValuesFrom}
    for subject, predicate, _ in graph:
        if predicate not in allowed_predicates:
            violations.append({"type": "unexpected_predicate", "resource": str(subject)})
    return violations


def precision_recall(expected: set[Any], actual: set[Any]) -> dict[str, Any]:
    true_positive = len(expected & actual)
    false_positive = len(actual - expected)
    false_negative = len(expected - actual)
    precision = true_positive / len(actual) if actual else (1.0 if not expected else 0.0)
    recall = true_positive / len(expected) if expected else (1.0 if not actual else 0.0)
    return {
        "true_positive": true_positive,
        "false_positive": false_positive,
        "false_negative": false_negative,
        "precision": precision,
        "recall": recall,
    }


def evaluate_generated_graph(
    case: TemplateCase,
    graph: "Graph",
    population: OntologyPopulation,
) -> dict[str, Any]:
    expected = expected_restrictions(case)
    actual = graph_restrictions(graph, case.class_uri)
    expected_quality = {item for item in expected if item[0] == HAS_QUALITY}
    actual_quality = {item for item in actual if item[0] == HAS_QUALITY}
    expected_activity = {item for item in expected if item[0] == PARTICIPANT_IN}
    actual_activity = {item for item in actual if item[0] == PARTICIPANT_IN}
    violations = structural_violations(
        graph,
        equipment_uris={term.uri for term in population.equipment_classes},
        quality_uris={term.uri for term in population.qualities},
        activity_uris={term.uri for term in population.activities},
    )
    oracle_graph = expected_graph(case)
    return {
        "case_id": case.case_id,
        "seed": case.seed,
        "class_uri": case.class_uri,
        "expected_restriction_count": len(expected),
        "actual_restriction_count": len(actual),
        "quality": precision_recall(expected_quality, actual_quality),
        "activity": precision_recall(expected_activity, actual_activity),
        "isomorphic": bool(isomorphic(oracle_graph, graph)),
        "expected_digest": graph_digest(oracle_graph),
        "actual_digest": graph_digest(graph),
        "structural_violations": violations,
        "missing": sorted([list(item) for item in expected - actual]),
        "unexpected": sorted([list(item) for item in actual - expected]),
        "pass": (
            actual == expected
            and not violations
            and bool(isomorphic(oracle_graph, graph))
        ),
    }


def save_case_manifest(path: Path | str, cases: Iterable[TemplateCase]) -> Path:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = {"schema_version": 1, "cases": [case.as_dict() for case in cases]}
    destination.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return destination


def load_case_manifest(path: Path | str) -> list[TemplateCase]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    cases = []
    for raw in data.get("cases", []):
        case_id = str(raw["case_id"])
        if not SAFE_CASE_ID.fullmatch(case_id):
            raise Ro1Error(f"unsafe case identifier: {case_id!r}")
        cases.append(
            TemplateCase(
                case_id=case_id,
                seed=int(raw["seed"]),
                class_uri=str(raw["class_uri"]),
                class_label=str(raw["class_label"]),
                qualities=tuple(OntologyTerm(**item) for item in raw["qualities"]),
                activities=tuple(OntologyTerm(**item) for item in raw["activities"]),
            )
        )
    if not cases:
        raise Ro1Error(f"case manifest contains no cases: {path}")
    return cases


def registered_seed_book(package_root: Path | str) -> SeedBook:
    return SeedBook.from_file(Path(package_root) / "config" / "seeds.yaml")
