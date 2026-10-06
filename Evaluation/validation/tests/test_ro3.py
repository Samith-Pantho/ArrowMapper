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
from validation.common.ro1_tools import RO1_MALFORMED_IRI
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
from validation.ro3_validation_effectiveness import (
    RO3_GRAPHDB_OPERATION_TIMEOUT,
    _clear_condition_graph,
    _load_condition_graph,
    condition_graph_batches,
)


CATALOGUE_PATH = PACKAGE_ROOT / "config" / "ro3_fault_catalogue.yaml"
IRI_CORPUS_PATH = PACKAGE_ROOT / "tests" / "fixtures" / "ro3_iri_oracle_corpus.json"


class _Oracle:
    def __init__(self, graph: Graph) -> None:
        self.graph = graph

    def entailed_objects_via_subproperties(self, subject: str, predicate: str):
        return set()


class Ro3CatalogueTests(unittest.TestCase):
    def test_registered_catalogue_has_expected_cell_cardinality(self) -> None:
        catalogue = load_catalogue(CATALOGUE_PATH)
        values = operators(catalogue)
        self.assertEqual(len(values), 19)
        row_combinations = sum(len(item.rows) for item in values)
        self.assertEqual(row_combinations, 33)
        self.assertEqual(row_combinations * 2, 66)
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
    def test_rfc_production_and_ro1_mutation_corpus(self) -> None:
        corpus = json.loads(IRI_CORPUS_PATH.read_text(encoding="utf-8"))
        cases = corpus["cases"]
        self.assertEqual(corpus["schema_version"], 1)
        self.assertGreaterEqual(len(cases), 30)
        self.assertEqual(len({case["id"] for case in cases}), len(cases))
        self.assertTrue(all(case["production"] for case in cases))
        self.assertIn(RO1_MALFORMED_IRI, {case["value"] for case in cases})
        self.assertTrue(any("RFC 3987" in source for source in corpus["sources"]))
        self.assertTrue(any("RO1" in source for source in corpus["sources"]))
        for case in cases:
            with self.subTest(case=case["id"], production=case["production"]):
                self.assertEqual(is_rfc3987_iri(case["value"]), case["valid"])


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

    def test_clean_status_follows_which_pca_terms_the_installed_template_licenses(self) -> None:
        """Layers 3 and 4 read PCA URIs only: the terms exist in every condition and
        the template's restrictions decide whether the class is licensed for them."""
        document = clean_document(self.case, self.oracle)
        expected = {"C0": "warning", "C1": "pass", "C2": "warning"}
        for condition, status in expected.items():
            context = OracleContext.from_graphs(
                self.oracle.graph, combined_condition_graph((self.case,), condition, 101)
            )
            result = evaluate_document(document, context)
            self.assertEqual(result["overall_status"], status, condition)
            if status == "warning":
                self.assertEqual(
                    {(item.layer, item.field) for item in result["tuples"]},
                    {("applicability", "pcaUri")}, condition,
                )
            else:
                self.assertEqual(result["tuples"], set(), condition)

    def test_an_internal_uri_is_never_a_term_existence_or_applicability_finding(self) -> None:
        document = clean_document(self.case, self.oracle)
        row = document["sections"][0]["qualities"][0]
        row["internalUri"] = "https://absent.example.test/ro3/internal"
        context = OracleContext.from_graphs(self.oracle.graph)
        reported = {
            (item.layer, item.field) for item in evaluate_document(document, context)["tuples"]
        }
        self.assertNotIn(("term_existence", "internalUri"), reported)
        self.assertNotIn(("applicability", "internalUri"), reported)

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
        # The catalogue changes during development, so it is listed without a pinned hash.
        self.assertNotIn("sha256", study["inputs"][0])
        self.assertTrue({
            "ro3/coverage_matrix.csv", "ro3/iri_differential.json", "ro3/metamorphic.json"
        }.issubset(study["planned_outputs"]))
        self.assertIn("C-RQ-SAVE-GATE", study["claim_ids"])


class Ro3GraphLoadTests(unittest.TestCase):
    def test_condition_graph_uses_direct_graphdb_upload_with_extended_timeout(self) -> None:
        from types import SimpleNamespace
        from unittest.mock import Mock

        response = SimpleNamespace(status_code=204, text="")
        session = Mock()
        session.post.return_value = response
        client = SimpleNamespace(
            graphdb_url="http://localhost:7330",
            repository="pca_rdl_validation_test",
            timeout=60.0,
            session=session,
        )

        graph = Graph()
        graph.add((URIRef("urn:ex:s"), URIRef("urn:ex:p"), URIRef("urn:ex:o")))
        sent = _load_condition_graph(
            client, graph, "urn:arrowmapper:validation:ro3:101:C0", batch_size=500
        )

        self.assertEqual(sent, 1)
        kwargs = session.post.call_args.kwargs
        self.assertEqual(
            session.post.call_args.args[0],
            "http://localhost:7330/repositories/pca_rdl_validation_test/statements",
        )
        self.assertEqual(kwargs["params"], {"context": "<urn:arrowmapper:validation:ro3:101:C0>"})
        self.assertEqual(kwargs["headers"], {"Content-Type": "text/turtle"})
        self.assertEqual(kwargs["timeout"], RO3_GRAPHDB_OPERATION_TIMEOUT)

    def test_a_large_condition_graph_is_loaded_in_several_requests(self) -> None:
        """One request per batch, so no single request waits on the whole graph."""
        from types import SimpleNamespace
        from unittest.mock import Mock

        session = Mock()
        session.post.return_value = SimpleNamespace(status_code=204, text="")
        client = SimpleNamespace(
            graphdb_url="http://localhost:7330",
            repository="pca_rdl_validation_test",
            timeout=60.0,
            session=session,
        )

        graph = Graph()
        for index in range(40):
            graph.add((URIRef(f"urn:ex:s{index}"), URIRef("urn:ex:p"), URIRef("urn:ex:o")))
        sent = _load_condition_graph(
            client, graph, "urn:arrowmapper:validation:ro3:101:C0", batch_size=10
        )

        self.assertEqual(sent, 4)
        self.assertEqual(session.post.call_count, 4)
        for call in session.post.call_args_list:
            self.assertEqual(
                call.kwargs["params"], {"context": "<urn:arrowmapper:validation:ro3:101:C0>"}
            )

    def test_a_read_timeout_is_retried_and_a_caller_can_shorten_the_wait(self) -> None:
        """RO4 re-sends triples already installed; a stalled request must not cost ten minutes each time."""
        from types import SimpleNamespace
        from unittest.mock import Mock, patch

        import requests

        session = Mock()
        session.post.side_effect = [
            requests.exceptions.ReadTimeout("stalled"),
            requests.exceptions.ConnectionError("dropped"),
            SimpleNamespace(status_code=204, text=""),
        ]
        client = SimpleNamespace(graphdb_url="http://localhost:7330", repository="r", timeout=60.0, session=session)
        graph = Graph()
        graph.add((URIRef("urn:ex:s"), URIRef("urn:ex:p"), URIRef("urn:ex:o")))
        with patch("validation.common.graph_load.time.sleep"):
            sent = _load_condition_graph(client, graph, "urn:g", batch_size=10, timeout=180.0)
        self.assertEqual(sent, 1)
        self.assertEqual(session.post.call_count, 3)
        self.assertTrue(all(call.kwargs["timeout"] == 180.0 for call in session.post.call_args_list))

    def test_a_timeout_that_never_clears_is_raised_after_the_last_attempt(self) -> None:
        from types import SimpleNamespace
        from unittest.mock import Mock, patch

        import requests

        session = Mock()
        session.post.side_effect = requests.exceptions.ReadTimeout("stalled")
        client = SimpleNamespace(graphdb_url="http://localhost:7330", repository="r", timeout=60.0, session=session)
        graph = Graph()
        graph.add((URIRef("urn:ex:s"), URIRef("urn:ex:p"), URIRef("urn:ex:o")))
        with patch("validation.common.graph_load.time.sleep"):
            with self.assertRaises(requests.exceptions.ReadTimeout):
                _load_condition_graph(client, graph, "urn:g", batch_size=10)
        self.assertEqual(session.post.call_count, 4)

    def test_condition_graph_cleanup_uses_the_retrying_drop_for_ro3_graphs(self) -> None:
        from types import SimpleNamespace
        from unittest.mock import Mock

        dropped = []
        session = Mock()
        client = SimpleNamespace(session=session, drop_graph=dropped.append)
        graph_name = "urn:arrowmapper:validation:ro3:101:C0"

        _clear_condition_graph(client, graph_name)

        # The removal goes through the client's own drop, which retries a timeout
        # or a 5xx and carries the long removal budget, instead of a bare POST.
        self.assertEqual(dropped, [graph_name])
        session.post.assert_not_called()

    def test_condition_graph_cleanup_refuses_non_ro3_graphs(self) -> None:
        from types import SimpleNamespace
        from unittest.mock import Mock

        dropped = []
        client = SimpleNamespace(session=Mock(), drop_graph=dropped.append)
        with self.assertRaisesRegex(RuntimeError, "non-RO3 validation graph"):
            _clear_condition_graph(client, "http://example.test/core")
        self.assertEqual(dropped, [])
        client.session.post.assert_not_called()


class Ro3ConditionBatchTests(unittest.TestCase):
    """A batch boundary must never fall inside a blank-node closure.

    Each batch is sent as its own Turtle document, so blank node labels are not
    shared between batches. Splitting a restriction across two batches would
    load two unrelated blank nodes, and the condition graph would be silently
    wrong -- the load would succeed and the validation results would be measured
    against a graph nobody intended. These tests reassemble the batches the way
    the server does, by parsing each one separately, and compare the complete
    restrictions rather than the triple count.
    """

    LIS = "http://rds.posccaesar.org/ontology/lis14/rdl/"
    PCA = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_"

    def _graph(self, classes: int = 40, per_class: int = 3) -> Graph:
        from rdflib import BNode, Literal
        from rdflib.namespace import OWL

        graph = Graph()
        for index in range(classes):
            class_uri = URIRef(f"{self.PCA}{100001000 + index}")
            for offset in range(per_class):
                restriction = BNode()
                graph.add((class_uri, RDFS.subClassOf, restriction))
                graph.add((restriction, RDF.type, OWL.Restriction))
                graph.add((
                    restriction,
                    OWL.onProperty,
                    URIRef(self.LIS + ("hasQuality" if offset % 2 else "participantIn")),
                ))
                graph.add((restriction, OWL.someValuesFrom, URIRef(f"{self.PCA}{100003800 + offset}")))
            graph.add((class_uri, RDFS.label, Literal(f"Class {index}")))
        return graph

    @staticmethod
    def _restrictions(graph: Graph) -> list[tuple[str, str, str]]:
        from rdflib.namespace import OWL

        found = []
        for class_uri, _, restriction in graph.triples((None, RDFS.subClassOf, None)):
            if (restriction, RDF.type, OWL.Restriction) not in graph:
                continue
            for prop in graph.objects(restriction, OWL.onProperty):
                for filler in graph.objects(restriction, OWL.someValuesFrom):
                    found.append((str(class_uri), str(prop), str(filler)))
        return sorted(found)

    def _reassemble(self, batches: list[Graph]) -> Graph:
        rebuilt = Graph()
        for batch in batches:
            rebuilt.parse(data=batch.serialize(format="turtle"), format="turtle")
        return rebuilt

    def test_every_restriction_survives_each_batch_size(self) -> None:
        graph = self._graph()
        expected = self._restrictions(graph)
        self.assertTrue(expected)
        for size in (500, 100, 25, 7, 1):
            with self.subTest(size=size):
                batches = condition_graph_batches(graph, size)
                rebuilt = self._reassemble(batches)
                self.assertEqual(len(rebuilt), len(graph))
                self.assertEqual(self._restrictions(rebuilt), expected)

    def test_a_closure_is_kept_whole_even_below_the_bound(self) -> None:
        # One class's closure is 1 subClassOf + 3 restriction triples, so a bound
        # of 1 cannot be honoured without splitting it. Keeping it whole is the
        # correct trade: the bound is a target, never a reason to corrupt a graph.
        batches = condition_graph_batches(self._graph(classes=2, per_class=1), 1)
        self.assertTrue(all(len(batch) >= 1 for batch in batches))
        self.assertEqual(sum(len(batch) for batch in batches), 2 * 5)

    def test_a_blank_node_no_named_subject_reaches_is_still_loaded(self) -> None:
        from rdflib import BNode
        from rdflib.namespace import OWL

        graph = self._graph(classes=1)
        orphan = BNode()
        graph.add((orphan, RDF.type, OWL.Restriction))
        batches = condition_graph_batches(graph, 4)
        self.assertEqual(sum(len(batch) for batch in batches), len(graph))

    def test_a_non_positive_batch_size_is_refused(self) -> None:
        for size in (0, -1):
            with self.subTest(size=size), self.assertRaises(ValueError):
                condition_graph_batches(self._graph(classes=1), size)


if __name__ == "__main__":
    unittest.main()
