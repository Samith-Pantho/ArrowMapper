from __future__ import annotations

import json
import hashlib
import sys
import unittest
from pathlib import Path

from rdflib import Graph, URIRef
from rdflib.namespace import RDF, RDFS, SH

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
EVALUATION_ROOT = PACKAGE_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.ro1 import OntologyPopulation, OntologyTerm, TemplateCase
from validation.common.ro3 import (
    CONDITIONS,
    Ro3Error,
    SHAPE_MODEL,
    ViolationTuple,
    apply_operator,
    clean_document,
    combined_condition_graph,
    load_catalogue,
    operators,
    pairwise_covering_array,
    pairwise_coverage,
    recompute_status,
    validate_catalogue,
    valid_layer_combinations,
)
from validation.common.ro3_oracle import OracleContext, evaluate_document, is_rfc3987_iri
from validation.common.ro3_shacl import generated_shapes, validate_document_shacl


CATALOGUE_PATH = PACKAGE_ROOT / "config" / "ro3_fault_catalogue.yaml"


class _Oracle:
    def __init__(self, graph: Graph) -> None:
        self.graph = graph

    def entailed_objects_via_subproperties(self, subject: str, predicate: str):
        return set()


class Ro3CatalogueTests(unittest.TestCase):
    def test_registered_catalogue_has_expected_cell_cardinality(self) -> None:
        catalogue = load_catalogue(CATALOGUE_PATH)
        values = operators(catalogue)
        self.assertEqual(len(values), 21)
        row_combinations = sum(len(item.rows) for item in values)
        self.assertEqual(row_combinations, 37)
        self.assertEqual(row_combinations * 2, 74)
        self.assertEqual(set(catalogue["conditions"]), set(CONDITIONS))

        interaction = catalogue["interaction_model"]
        combinations = valid_layer_combinations(catalogue)
        self.assertEqual(len(combinations), interaction["tier_b_valid_combinations"])
        self.assertEqual(
            interaction["tier_b_raw_combinations_excluding_all_none"] - len(combinations),
            interaction["tier_b_constraint_exclusions"],
        )

    def test_pairwise_generator_is_checked_against_full_pair_universe(self) -> None:
        parameters = {"a": ("0", "1"), "b": ("x", "y", "z"), "c": ("m", "n")}
        rows = pairwise_covering_array(parameters)
        result = pairwise_coverage(rows, parameters)
        self.assertEqual(result["coverage"], 1.0)
        self.assertEqual(result["covered"], result["required"])

    def test_registered_pairwise_counts_are_frozen(self) -> None:
        catalogue = load_catalogue(CATALOGUE_PATH)
        rows = pairwise_covering_array(SHAPE_MODEL)
        result = pairwise_coverage(rows, SHAPE_MODEL)
        interaction = catalogue["interaction_model"]
        self.assertEqual(len(rows), interaction["tier_c_pairwise_rows"])
        self.assertEqual(result["required"], interaction["tier_c_required_pairs"])
        self.assertEqual(result["covered"], result["required"])

    def test_unknown_catalogue_input_fails_instead_of_being_ignored(self) -> None:
        catalogue = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))
        catalogue["unregistered_option"] = True
        with self.assertRaises(Ro3Error):
            validate_catalogue(catalogue)


class Ro3IriOracleTests(unittest.TestCase):
    def test_registered_valid_controls(self) -> None:
        for value in (
            "https://example.test/mått",
            "https://example.test/path?q=\ue000",
            "file:///tmp/value",
            "urn:example:value",
            "https://[2001:db8::1]/value",
            "https://example.test/a%20b",
            "HTTP://example.test/value",
        ):
            self.assertTrue(is_rfc3987_iri(value), value)

    def test_registered_invalid_operators(self) -> None:
        for value in (
            "relative/path", "https://example.test/a b", "https://example.test/%G1",
            "1http://example.test/x", "https://example.test/x#\ue000",
            "https://example.test:nope/x", "https://[2001:db8:::1]/x",
        ):
            self.assertFalse(is_rfc3987_iri(value), value)


class Ro3OracleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.class_term = OntologyTerm("http://example.test/Class", "Class")
        self.quality = OntologyTerm("http://example.test/Quality", "Quality")
        self.activity = OntologyTerm("http://example.test/Activity", "Activity")
        self.case = TemplateCase(
            case_id="s01-c001", seed=101, class_uri=self.class_term.uri,
            class_label=self.class_term.label, qualities=(self.quality,), activities=(self.activity,),
        )
        self.population = OntologyPopulation(
            equipment_classes=(self.class_term, OntologyTerm("http://example.test/OtherClass", "Other")),
            qualities=(self.quality, OntologyTerm("http://example.test/OtherQuality", "Other quality")),
            activities=(self.activity, OntologyTerm("http://example.test/OtherActivity", "Other activity")),
            source_paths=(),
        )
        source = Graph()
        for term in (self.class_term, self.quality, self.activity):
            source.add((URIRef(term.uri), RDF.type, RDFS.Resource))
            source.add((URIRef(term.uri), RDFS.label, URIRef("http://example.test/label")))
        self.oracle = _Oracle(source)

    def test_c0_and_c1_clean_statuses_follow_registered_model(self) -> None:
        document = clean_document(self.case, self.oracle)
        c0 = OracleContext.from_graphs(self.oracle.graph, combined_condition_graph((self.case,), "C0", 101))
        c1 = OracleContext.from_graphs(self.oracle.graph, combined_condition_graph((self.case,), "C1", 101))
        self.assertEqual(evaluate_document(document, c0)["overall_status"], "error")
        self.assertEqual(evaluate_document(document, c1)["overall_status"], "pass")

    def test_completeness_mutation_has_registered_location(self) -> None:
        catalogue = load_catalogue(CATALOGUE_PATH)
        operator = next(item for item in operators(catalogue) if item.id == "CMP-DTYPE")
        document = clean_document(self.case, self.oracle)
        mutated, target = apply_operator(document, operator, "quality", population=self.population)
        context = OracleContext.from_graphs(self.oracle.graph, combined_condition_graph((self.case,), "C1", 101))
        result = evaluate_document(mutated, context)
        self.assertIn(
            ViolationTuple("completeness", target["section_id"], target["row_id"], "dataType", "warning"),
            result["tuples"],
        )

    def test_shacl_engine_agrees_on_clean_and_missing_field_cases(self) -> None:
        catalogue = load_catalogue(CATALOGUE_PATH)
        shapes = generated_shapes(catalogue)
        self.assertTrue(any(shapes.triples((None, SH.minCount, None))))
        self.assertTrue(any(shapes.triples((None, SH.sparql, None))))
        context = OracleContext.from_graphs(
            self.oracle.graph, combined_condition_graph((self.case,), "C1", 101)
        )
        clean = clean_document(self.case, self.oracle)
        clean_findings, conforms, _ = validate_document_shacl(clean, context, catalogue)
        self.assertTrue(conforms)
        self.assertEqual(clean_findings, set())

        operator = next(item for item in operators(catalogue) if item.id == "CMP-DTYPE")
        mutated, _ = apply_operator(clean, operator, "quality", population=self.population)
        expected = evaluate_document(mutated, context)["tuples"]
        findings, conforms, _ = validate_document_shacl(mutated, context, catalogue)
        self.assertFalse(conforms)
        self.assertEqual(findings, expected)

    def test_status_precedence_and_ablation(self) -> None:
        values = {
            ViolationTuple("applicability", "s", "r", "pcaUri", "warning"),
            ViolationTuple("term_existence", "s", "r", "pcaUri", "error"),
        }
        self.assertEqual(recompute_status(values), "error")
        self.assertEqual(recompute_status({item for item in values if item.layer != "term_existence"}), "warning")


class Ro3RegistrationTests(unittest.TestCase):
    def test_preregistration_names_every_phase_six_output(self) -> None:
        prereg = json.loads((PACKAGE_ROOT / "config" / "preregistration.yaml").read_text(encoding="utf-8"))
        study = next(item for item in prereg["studies"] if item["id"] == "E-RO3")
        self.assertEqual(study["inputs"][0]["path"], "Evaluation/validation/config/ro3_fault_catalogue.yaml")
        self.assertEqual(
            study["inputs"][0]["sha256"],
            hashlib.sha256(CATALOGUE_PATH.read_bytes()).hexdigest(),
        )
        self.assertTrue({
            "ro3/coverage_matrix.csv", "ro3/iri_differential.json", "ro3/metamorphic.json"
        }.issubset(study["planned_outputs"]))
        self.assertIn("C-RQ-SAVE-GATE", study["claim_ids"])


if __name__ == "__main__":
    unittest.main()
