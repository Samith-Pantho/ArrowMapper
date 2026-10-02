from __future__ import annotations

import sys
import unittest
from pathlib import Path

from rdflib import BNode, Graph, Literal, URIRef
from rdflib.namespace import OWL, RDF, RDFS

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
EVALUATION_ROOT = PACKAGE_ROOT.parent
REPO_ROOT = EVALUATION_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.rdl_oracle import RdlOracle
from validation.common.ro1 import (
    HAS_QUALITY,
    PARTICIPANT_IN,
    OntologyPopulation,
    OntologyTerm,
)
from validation.common.ro1_api import Ro1ApiClient
from validation.common.ro2 import (
    OM2_SYMBOL,
    PCA_DEFAULT_UNIT,
    api_units,
    compare_offered_classes,
    compare_selection,
    direct_pca_units,
    entailed_units,
    explicit_seealso_units,
    licensed_properties_with_template,
    offered_classes,
    unit_comparison,
)
from validation.common.ro2_cost import (
    apply_mental_heuristics,
    calculate_klm,
    registered_sequence,
)
from validation.ro2_klm_model import determine_verdict
from validation.ro2_selection_correctness import (
    batches,
    boundary_control,
    should_report_progress,
)
from validation.ro2_walkthrough_repeated import _class_latency


class Ro2OracleTests(unittest.TestCase):
    def test_template_batches_are_bounded_and_complete(self) -> None:
        result = batches(list(range(47)), 20)
        self.assertEqual([len(batch) for batch in result], [20, 20, 7])
        self.assertEqual([value for batch in result for value in batch], list(range(47)))
        with self.assertRaises(ValueError):
            batches([1], 0)

    def _boundary(self, qualities, activities, payload):
        term = OntologyTerm("http://example.test/Class", "Class")
        return boundary_control("largest_decision_set", 1, term,
                                (set(qualities), set(activities)), payload)

    def test_a_boundary_control_over_an_empty_decision_set_cannot_pass(self) -> None:
        # The defect this guards against: ranking classes on the pinned source
        # alone scores every equipment class zero, so both ends of the range
        # designate an empty set, and an empty expectation against an empty
        # response passes without the comparison being exercised at all.
        result = self._boundary(set(), set(), {"qualities": [], "activities": []})
        self.assertFalse(result["non_empty"])
        self.assertFalse(result["pass"])
        self.assertTrue(result["comparison"]["pass"])
        self.assertEqual(result["decision_set_size"], 0)

    def test_a_boundary_control_passes_on_a_matching_non_empty_set(self) -> None:
        result = self._boundary(
            {"http://example.test/Q"},
            {"http://example.test/A"},
            {"qualities": [{"quality": "http://example.test/Q"}],
             "activities": [{"activity": "http://example.test/A"}]},
        )
        self.assertTrue(result["non_empty"])
        self.assertTrue(result["pass"])
        self.assertEqual(result["decision_set_size"], 2)
        self.assertEqual(result["name"], "largest_decision_set")
        self.assertEqual(result["seed"], 1)

    def test_a_boundary_control_fails_when_the_response_disagrees(self) -> None:
        result = self._boundary(
            {"http://example.test/Q"}, set(),
            {"qualities": [{"quality": "http://example.test/Other"}], "activities": []},
        )
        self.assertTrue(result["non_empty"])
        self.assertFalse(result["pass"])

    def test_selection_progress_reports_intervals_and_completion(self) -> None:
        self.assertFalse(should_report_progress(99, 2340))
        self.assertTrue(should_report_progress(100, 2340))
        self.assertTrue(should_report_progress(2340, 2340))

    def setUp(self) -> None:
        self.class_uri = "http://example.test/Class"
        self.parent_uri = "http://example.test/Parent"
        self.quality_uri = "http://example.test/Quality"
        self.activity_uri = "http://example.test/Activity"
        self.unit_uri = "http://example.test/Unit"
        graph = Graph()
        graph.add((URIRef(self.class_uri), RDFS.subClassOf, URIRef(self.parent_uri)))
        for predicate, filler in (
            (HAS_QUALITY, self.quality_uri),
            (PARTICIPANT_IN, self.activity_uri),
        ):
            restriction = BNode()
            graph.add((URIRef(self.parent_uri), RDFS.subClassOf, restriction))
            graph.add((restriction, RDF.type, OWL.Restriction))
            graph.add((restriction, OWL.onProperty, URIRef(predicate)))
            graph.add((restriction, OWL.someValuesFrom, URIRef(filler)))
        graph.add((URIRef(PCA_DEFAULT_UNIT), RDFS.subPropertyOf, RDFS.seeAlso))
        graph.add((URIRef(self.quality_uri), URIRef(PCA_DEFAULT_UNIT), URIRef(self.unit_uri)))
        graph.add((URIRef(self.unit_uri), RDFS.label, Literal("kelvin")))
        graph.add((URIRef(self.unit_uri), URIRef(OM2_SYMBOL), Literal("K")))
        self.oracle = RdlOracle(graph, ())
        self.population = OntologyPopulation(
            equipment_classes=(OntologyTerm(self.class_uri, "Class"),),
            qualities=(OntologyTerm(self.quality_uri, "Quality"),),
            activities=(OntologyTerm(self.activity_uri, "Activity"),),
            source_paths=(),
        )

    def test_a_superclass_template_row_is_licensed_for_the_subclass(self) -> None:
        # The distinguishing behaviour: a restriction stored against a named
        # superclass is an administrator selection recorded one level up, and the
        # retrieval walks named superclasses before matching the asserted
        # restriction. Removing that walk would silently narrow the application
        # to this class's own rows, so this must fail if it is ever dropped.
        from validation.common.ro1 import TemplateCase

        parent_case = TemplateCase(
            case_id="parent",
            seed=1,
            class_uri=self.parent_uri,
            class_label="Parent",
            qualities=(OntologyTerm(self.quality_uri, "Quality"),),
            activities=(OntologyTerm(self.activity_uri, "Activity"),),
        )
        qualities, activities = licensed_properties_with_template(
            self.oracle, self.population, self.class_uri, {self.parent_uri: parent_case}
        )
        self.assertEqual(qualities, {self.quality_uri})
        self.assertEqual(activities, {self.activity_uri})

    def test_a_reference_ontology_restriction_alone_licenses_nothing(self) -> None:
        # setUp puts both restrictions in the pinned source graph and no template
        # row anywhere. The application reads only template graphs, so the
        # decision set is empty.
        qualities, activities = licensed_properties_with_template(
            self.oracle, self.population, self.class_uri, {}
        )
        self.assertEqual(qualities, set())
        self.assertEqual(activities, set())

    def test_selection_comparison_detects_wrong_class_or_omission(self) -> None:
        result = compare_selection(
            {self.quality_uri},
            {self.activity_uri},
            {"qualities": [], "activities": [{"activity": self.activity_uri}]},
        )
        self.assertFalse(result["pass"])
        self.assertEqual(result["quality"]["recall"], 0.0)

    def _parented_quality_fixture(self, quality_parent: str):
        """A selected quality that has one broader quality term above it."""
        self.oracle.graph.add(
            (URIRef(self.quality_uri), RDFS.subClassOf, URIRef(quality_parent))
        )
        population = OntologyPopulation(
            equipment_classes=self.population.equipment_classes,
            qualities=(
                *self.population.qualities,
                OntologyTerm(quality_parent, "Quality parent"),
            ),
            activities=self.population.activities,
            source_paths=(),
        )
        from validation.common.ro1 import TemplateCase

        case = TemplateCase(
            case_id="case",
            seed=1,
            class_uri=self.class_uri,
            class_label="Class",
            qualities=(OntologyTerm(self.quality_uri, "Quality"),),
            activities=(),
        )
        return population, case

    def test_a_broader_filler_term_is_never_licensed(self) -> None:
        # Selecting a narrow quality does not license the broader quality above
        # it, whether or not another class selects that broader term: the
        # application matches only restrictions asserted in a template graph, so
        # it cannot reach a broader restriction class the store derived.
        quality_parent = "http://example.test/QualityParent"
        population, case = self._parented_quality_fixture(quality_parent)
        from validation.common.ro1 import TemplateCase

        other = TemplateCase(
            case_id="other",
            seed=1,
            class_uri="http://example.test/Other",
            class_label="Other",
            qualities=(OntologyTerm(quality_parent, "Quality parent"),),
            activities=(),
        )
        for label, cases in (
            ("nobody else selects it", {self.class_uri: case}),
            ("another class selects it", {self.class_uri: case, other.class_uri: other}),
        ):
            with self.subTest(label):
                qualities, _ = licensed_properties_with_template(
                    self.oracle, population, self.class_uri, cases
                )
                self.assertEqual(qualities, {self.quality_uri})

    def test_a_narrower_filler_term_is_never_licensed(self) -> None:
        # The other direction: licensing a class for a broad quality says nothing
        # about which narrower kind applies, so no subtype may be expected -- not
        # even one another class selects.
        narrow = "http://example.test/QualityChild"
        self.oracle.graph.add((URIRef(narrow), RDFS.subClassOf, URIRef(self.quality_uri)))
        population = OntologyPopulation(
            equipment_classes=self.population.equipment_classes,
            qualities=(*self.population.qualities, OntologyTerm(narrow, "Quality child")),
            activities=self.population.activities,
            source_paths=(),
        )
        from validation.common.ro1 import TemplateCase

        broad_case = TemplateCase(
            case_id="broad",
            seed=1,
            class_uri=self.class_uri,
            class_label="Class",
            qualities=(OntologyTerm(self.quality_uri, "Quality"),),
            activities=(),
        )
        narrow_case = TemplateCase(
            case_id="narrow",
            seed=1,
            class_uri="http://example.test/Other",
            class_label="Other",
            qualities=(OntologyTerm(narrow, "Quality child"),),
            activities=(),
        )
        qualities, _ = licensed_properties_with_template(
            self.oracle,
            population,
            self.class_uri,
            {self.class_uri: broad_case, narrow_case.class_uri: narrow_case},
        )
        self.assertEqual(qualities, {self.quality_uri})

    def _offered_case(self, **overrides):
        from validation.common.ro1 import TemplateCase

        defaults = dict(
            case_id="case",
            seed=1,
            class_uri=self.class_uri,
            class_label="Class",
            qualities=(OntologyTerm(self.quality_uri, "Quality"),),
            activities=(),
        )
        defaults.update(overrides)
        return TemplateCase(**defaults)

    def test_offered_classes_lists_every_class_the_template_licenses(self) -> None:
        case = self._offered_case()
        self.assertEqual(
            offered_classes({self.class_uri: case}), {self.class_uri: "Class"}
        )

    def test_offered_classes_omits_a_class_with_no_fillers(self) -> None:
        # A class the template maps with nothing selected carries no restriction,
        # so the production query cannot return it and it must not be expected.
        case = self._offered_case(qualities=(), activities=())
        self.assertEqual(offered_classes({self.class_uri: case}), {})

    def test_offered_class_comparison_accepts_the_exact_list(self) -> None:
        result = compare_offered_classes(
            {self.class_uri: "Class"},
            [{"classUri": self.class_uri, "classLabel": "Class"}],
        )
        self.assertTrue(result["pass"])
        self.assertEqual(result["recall"], 1.0)
        self.assertEqual(result["label_accuracy"], 1.0)

    def test_offered_class_comparison_detects_a_class_the_engineer_cannot_select(self) -> None:
        result = compare_offered_classes({self.class_uri: "Class"}, [])
        self.assertFalse(result["pass"])
        self.assertEqual(result["missing_classes"], [self.class_uri])
        self.assertEqual(result["recall"], 0.0)

    def test_offered_class_comparison_detects_an_unmapped_class_being_offered(self) -> None:
        result = compare_offered_classes(
            {self.class_uri: "Class"},
            [
                {"classUri": self.class_uri, "classLabel": "Class"},
                {"classUri": "http://example.test/Unmapped", "classLabel": "Unmapped"},
            ],
        )
        self.assertFalse(result["pass"])
        self.assertEqual(result["unexpected_classes"], ["http://example.test/Unmapped"])
        self.assertEqual(result["precision"], 0.5)

    def test_offered_class_comparison_detects_a_wrong_label_on_a_present_class(self) -> None:
        # The URI set matches, so only the label check can catch this.
        result = compare_offered_classes(
            {self.class_uri: "Class"},
            [{"classUri": self.class_uri, "classLabel": "Wrong name"}],
        )
        self.assertFalse(result["pass"])
        self.assertEqual(result["recall"], 1.0)
        self.assertEqual(result["label_accuracy"], 0.0)
        self.assertEqual(result["label_mismatches"][0]["actual_label"], "Wrong name")

    def test_the_engineer_session_selects_the_non_administrator_fixture(self) -> None:
        # mapped-classes-with-labels answers 403 for an administrator, so the
        # engineer-facing reads must authenticate as the standard user.
        from validation.seed_test_data import load_fixture_config

        config = load_fixture_config()
        company_a = next(
            company
            for company in config["companies"]
            if company["company_name"] == "Company A"
        )
        roles = {account["role"] for account in company_a["accounts"]}
        self.assertIn("user", roles)
        self.assertIn("admin", roles)

    def test_subproperty_entailment_is_distinct_from_explicit_seealso(self) -> None:
        direct = direct_pca_units(self.oracle, self.quality_uri)
        entailed = entailed_units(self.oracle, self.quality_uri)
        explicit = explicit_seealso_units(self.oracle, self.quality_uri)
        self.assertEqual(direct, entailed)
        self.assertEqual(explicit, set())

    def test_unit_comparison_checks_uri_label_and_symbol(self) -> None:
        expected = entailed_units(self.oracle, self.quality_uri)
        actual = api_units(
            ({"uom": self.unit_uri, "uomLabel": "kelvin", "uomSymbol": "wrong"},)
        )
        result = unit_comparison(expected, actual)
        self.assertEqual(result["precision"], 1.0)
        self.assertEqual(result["recall"], 1.0)
        self.assertEqual(result["label_accuracy"], 1.0)
        self.assertEqual(result["symbol_accuracy"], 0.0)
        self.assertFalse(result["pass"])


class Ro2PinnedPopulationTests(unittest.TestCase):
    def test_api_client_exposes_complete_quality_catalogue(self) -> None:
        self.assertTrue(callable(getattr(Ro1ApiClient, "all_qualities", None)))

    def test_registered_unit_properties_are_subproperties_of_seealso(self) -> None:
        oracle = RdlOracle.from_repository(REPO_ROOT)
        properties = oracle.subproperties(str(RDFS.seeAlso))
        self.assertIn(PCA_DEFAULT_UNIT, properties)
        self.assertIn(
            "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003769", properties
        )


class Ro2CostTests(unittest.TestCase):
    def test_mental_heuristic_preserves_raw_sequence_and_removes_field_mental_ops(self) -> None:
        original = registered_sequence(
            class_keystrokes=4, field_keystrokes=[3, 5, 2], response_seconds=0.8
        )
        after = apply_mental_heuristics(original)
        self.assertEqual(sum(item.kind == "M" for item in original), 5)
        self.assertEqual(sum(item.kind == "M" for item in after), 2)
        self.assertEqual(sum(item.kind == "K" for item in after), 16)

    def test_klm_overlaps_response_with_following_mental_operator(self) -> None:
        times = {"K": 0.2, "P": 1.1, "H": 0.4, "M": 1.35}
        short = apply_mental_heuristics(
            registered_sequence(class_keystrokes=1, field_keystrokes=[], response_seconds=1.0)
        )
        long = apply_mental_heuristics(
            registered_sequence(class_keystrokes=1, field_keystrokes=[], response_seconds=2.0)
        )
        self.assertEqual(calculate_klm(short, times, uncertainty=0.21)["contributions_seconds"]["R"], 0.0)
        self.assertAlmostEqual(calculate_klm(long, times, uncertainty=0.21)["contributions_seconds"]["R"], 0.65)

    def test_uncertainty_band_is_plus_or_minus_twenty_one_percent(self) -> None:
        result = calculate_klm(
            registered_sequence(class_keystrokes=0, field_keystrokes=[], response_seconds=0),
            {"K": 0.2, "P": 1.1, "H": 0.4, "M": 1.35},
            uncertainty=0.21,
        )
        self.assertAlmostEqual(result["lower_seconds"], result["predicted_seconds"] * 0.79)
        self.assertAlmostEqual(result["upper_seconds"], result["predicted_seconds"] * 1.21)

    def test_request_capture_selects_the_matching_class_latency(self) -> None:
        uri = "http://example.test/Class"
        trace = [
            {"url": "http://localhost/api/v1/other", "latency_ms": 9},
            {"url": f"http://localhost/api/v1/ontology/class-mappings?class_uri={uri}", "latency_ms": 1400},
        ]
        self.assertEqual(_class_latency(trace, uri), 1400)

    def test_cost_verdict_requires_complete_successful_latency_data(self) -> None:
        self.assertEqual(determine_verdict(observed=2, expected=3, failures=0, missing_latency=0, modelled=2), "pending")
        self.assertEqual(determine_verdict(observed=3, expected=3, failures=1, missing_latency=0, modelled=3), "partially_supported")
        self.assertEqual(determine_verdict(observed=3, expected=3, failures=0, missing_latency=0, modelled=3), "supported")


if __name__ == "__main__":
    unittest.main()
