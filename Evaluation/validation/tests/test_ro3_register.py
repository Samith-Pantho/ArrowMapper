"""Tests for the RO3 plan-versus-implementation register fixes."""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

from rdflib import BNode, Graph, URIRef
from rdflib.namespace import OWL, RDF, RDFS, SH

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
EVALUATION_ROOT = PACKAGE_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.clear_ro_outputs import SCRIPT_OUTPUTS, SCRIPT_REQUIRES
from validation.common.ro1 import HAS_QUALITY, OntologyPopulation, OntologyTerm, TemplateCase
from validation.common.ro3 import (
    Ro3Error,
    ViolationTuple,
    apply_operator,
    clean_document,
    combined_condition_graph,
    document_reductions,
    iri_near_miss,
    layer_severity_map,
    load_catalogue,
    operators,
    recompute_status,
    reduce_to_fixpoint,
    string_reductions,
    triage_disagreement,
    validate_catalogue,
)
from validation.common.ro3_oracle import (
    REQUIRED_FIELDS,
    OracleContext,
    evaluate_document,
    is_rfc3987_iri,
)
from validation.common.ro3_shacl import (
    GraphFacts,
    generated_shapes,
    planted_controls,
    validate_document_shacl,
)
from validation.ro3_iri_differential import (
    LEVEL_ONE_ALPHABET,
    classify_iri_disagreement,
    generated_strings,
    shacl_pattern_verdicts,
)
from validation.ro3_layer_ablation import ablation_effect, ablation_verdict
from validation.ro3_shacl_differential import shacl_verdict
from validation.ro3_metamorphic_relations import stratified_sample
from validation.ro3_validation_effectiveness import (
    boundary_behaviour,
    catalogue_differences,
    localisation_accuracy,
)


CATALOGUE_PATH = PACKAGE_ROOT / "config" / "ro3_fault_catalogue.yaml"


def _tuple(layer: str, field: str = "internalUri", severity: str = "error", row: str = "q1") -> ViolationTuple:
    return ViolationTuple(layer, "s1", row, field, severity)


class _Oracle:
    def __init__(self, graph: Graph) -> None:
        self.graph = graph

    def entailed_objects_via_subproperties(self, subject: str, predicate: str):
        return set()


class CatalogueRegistrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.catalogue = load_catalogue(CATALOGUE_PATH)

    def test_every_operator_registers_its_transformation_rule(self) -> None:
        for operator in operators(self.catalogue):
            self.assertTrue(operator.rule, operator.id)
        broken = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))
        del broken["operators"][0]["rule"]
        with self.assertRaises(Ro3Error):
            validate_catalogue(broken)

    def test_oracle_required_fields_equal_the_registered_table(self) -> None:
        registered = {name: tuple(values) for name, values in self.catalogue["required_fields"].items()}
        self.assertEqual(registered, REQUIRED_FIELDS)

    def test_boundary_controls_register_their_behaviours(self) -> None:
        by_id = {item["id"]: item["behaviours"] for item in self.catalogue["boundary_controls"]}
        self.assertEqual(set(by_id["MALFORMED-CLASS"]), {"applicability_unavailable", "matches_oracle"})
        broken = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))
        broken["boundary_controls"] = ["MALFORMED-CLASS", "NO-CLASS", "EMPTY-SECTIONS", "EMPTY-REQUEST"]
        with self.assertRaises(Ro3Error):
            validate_catalogue(broken)

    def test_layer_severities_are_uniform_and_drive_the_shapes(self) -> None:
        severities = layer_severity_map(self.catalogue)
        self.assertEqual(severities["completeness"], "warning")
        changed = copy.deepcopy(self.catalogue)
        for item in changed["operators"]:
            if item["layer"] == "completeness":
                item["severity"] = "error"
        before = generated_shapes(self.catalogue).serialize(format="turtle")
        after = generated_shapes(changed).serialize(format="turtle")
        self.assertNotEqual(before, after)

    def test_materialised_catalogue_is_compared_field_by_field(self) -> None:
        self.assertEqual(catalogue_differences(self.catalogue, dict(self.catalogue)), [])
        drifted = {**self.catalogue, "sampling": {**self.catalogue["sampling"], "class_stride": 7}}
        self.assertEqual(catalogue_differences(self.catalogue, drifted), ["sampling"])


class OperatorRuleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.catalogue = load_catalogue(CATALOGUE_PATH)
        self.by_id = {item.id: item for item in operators(self.catalogue)}
        self.terms = [OntologyTerm(f"http://example.test/q/{n:03d}", f"Quality {n}") for n in range(12)]
        activities = [OntologyTerm(f"http://example.test/a/{n:03d}", f"Activity {n}") for n in range(12)]
        classes = [OntologyTerm("http://example.test/Class", "Class")]
        self.population = OntologyPopulation(
            equipment_classes=tuple(classes), qualities=tuple(self.terms),
            activities=tuple(activities), source_paths=(),
        )
        self.case = TemplateCase(
            case_id="s01-c001", seed=101, class_uri=classes[0].uri, class_label="Class",
            qualities=(self.terms[0],), activities=(activities[0],),
        )
        self.oracle = _Oracle(Graph())
        self.document = clean_document(self.case, self.oracle)

    def test_near_miss_is_a_well_formed_iri_the_context_does_not_mention(self) -> None:
        mentioned = {term.uri for term in self.terms}
        mutated, target = apply_operator(
            self.document, self.by_id["EXI-NEARMISS"], "quality", population=self.population,
            mentioned=lambda value: value in mentioned,
        )
        row = mutated["sections"][0]["qualities"][0]
        self.assertEqual(target["field"], "pcaUri")
        self.assertNotIn(row["pcaUri"], mentioned)
        self.assertTrue(is_rfc3987_iri(row["pcaUri"]))
        self.assertEqual(sum(a != b for a, b in zip(row["pcaUri"], self.terms[0].uri)), 1)

    def test_near_miss_that_cannot_be_absent_is_refused(self) -> None:
        with self.assertRaises(Ro3Error):
            iri_near_miss(
                "http://example.test/q/000", alphabet="0123456789",
                mentioned=lambda value: True, valid=is_rfc3987_iri,
            )

    def test_app_pca_varies_with_the_case_and_skips_licensed_terms(self) -> None:
        licensed = {self.terms[1].uri, self.terms[2].uri}
        chosen = set()
        for case_index in range(6):
            mutated, _ = apply_operator(
                self.document, self.by_id["APP-PCA"], "quality", population=self.population,
                case_index=case_index, applicable=lambda cls, value, kind: value in licensed,
            )
            value = mutated["sections"][0]["qualities"][0]["pcaUri"]
            self.assertNotIn(value, licensed)
            self.assertNotEqual(value, self.terms[0].uri)
            chosen.add(value)
        self.assertGreater(len(chosen), 1)

    def test_variant_is_not_tied_to_the_target_field(self) -> None:
        operator = self.by_id["IRI-CHAR"]
        seen: dict[str, set[str]] = {"internalUri": set(), "pcaUri": set()}
        for case_index in range(20):
            mutated, target = apply_operator(
                self.document, operator, "quality", population=self.population, case_index=case_index
            )
            seen[target["field"]].add(mutated["sections"][0]["qualities"][0][target["field"]])
        self.assertEqual(len(seen["internalUri"]), 10)
        self.assertEqual(len(seen["pcaUri"]), 10)

    def test_rules_not_code_supply_the_constants(self) -> None:
        operator = self.by_id["IRI-PORT"]
        changed = type(operator)(**{**operator.__dict__, "rule": {"value": "https://x.example.test:bad/"}})
        mutated, _ = apply_operator(self.document, changed, "quality", population=self.population)
        self.assertEqual(mutated["sections"][0]["qualities"][0]["internalUri"], "https://x.example.test:bad/")


class OracleCorpusTests(unittest.TestCase):
    def test_level_one_can_reach_ascii_whitespace_boundaries(self) -> None:
        self.assertTrue({"\t", "\n", "\r", "\v", "\f"} <= set(LEVEL_ONE_ALPHABET))

    def test_scoped_ipv6_and_trailing_newline_are_not_iris(self) -> None:
        self.assertFalse(is_rfc3987_iri("https://[fe80::1%eth0]/v"))
        self.assertFalse(is_rfc3987_iri("https://example.test/a\n"))
        self.assertFalse(is_rfc3987_iri("urn:example:value\n"))

    def test_registered_mutation_values_are_all_invalid(self) -> None:
        catalogue = load_catalogue(CATALOGUE_PATH)
        for operator in operators(catalogue):
            if operator.layer != "iri_syntax":
                continue
            rule = operator.rule
            values = (
                rule.get("values")
                or ([rule["value"]] if "value" in rule else [
                    rule["template"].replace("{c}", character) for character in rule["characters"]
                ])
            )
            for value in values:
                self.assertFalse(is_rfc3987_iri(value), (operator.id, value))


class TriageAndReductionTests(unittest.TestCase):
    def test_all_four_categories_are_reachable(self) -> None:
        self.assertEqual(triage_disagreement(True, True, True), "")
        self.assertEqual(triage_disagreement(True, False, True), "production_defect")
        self.assertEqual(triage_disagreement(True, True, False), "shacl_encoding_difference")
        self.assertEqual(triage_disagreement(True, False, False), "oracle_defect")
        self.assertEqual(triage_disagreement(1, 2, 3), "unregistered_policy_question")

    def test_sentinels_are_a_registered_exemption_and_nothing_else_is(self) -> None:
        sentinels = {"-", ""}
        self.assertEqual(
            classify_iri_disagreement("", False, True, False, sentinels), "registered_policy_exemption"
        )
        self.assertEqual(
            classify_iri_disagreement("-", False, True, False, sentinels), "registered_policy_exemption"
        )
        self.assertEqual(
            classify_iri_disagreement("x y", False, True, False, sentinels), "production_defect"
        )

    def test_reduction_stops_at_a_fixpoint_with_the_disagreement_intact(self) -> None:
        value = "https://example.test/aaaa b/zzzz?q=1"
        smallest, summary = reduce_to_fixpoint(value, string_reductions(), lambda c: " " in c)
        self.assertEqual(smallest, " ")
        self.assertTrue(summary["fixpoint"])

    def test_reduction_reports_an_exhausted_budget(self) -> None:
        _, summary = reduce_to_fixpoint(
            "a" * 40 + " ", string_reductions(), lambda c: " " in c, max_evaluations=2
        )
        self.assertFalse(summary["fixpoint"])

    def test_document_reduction_deletes_sections_rows_and_shortens_values(self) -> None:
        row = {"id": "q", "pcaUri": "http://example.test/p", "internalUri": "http://example.test/i", "internalName": "name"}
        document = {"sections": [
            {"id": "s1", "pcaClass": {"pcaUri": "http://example.test/c"}, "qualities": [dict(row), dict(row, id="q2")], "activities": []},
            {"id": "s2", "pcaClass": {"pcaUri": "http://example.test/c"}, "qualities": [dict(row, id="q3")], "activities": []},
        ]}
        smallest, _ = reduce_to_fixpoint(
            document, document_reductions(),
            lambda candidate: any(
                r["internalUri"] == "http://example.test/i"
                for s in candidate["sections"] for r in s["qualities"]
            ),
        )
        self.assertEqual(len(smallest["sections"]), 1)
        self.assertEqual(len(smallest["sections"][0]["qualities"]), 1)
        self.assertEqual(smallest["sections"][0]["qualities"][0]["internalName"], "x")


class ShaclIndependenceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.catalogue = load_catalogue(CATALOGUE_PATH)

    def test_planted_faults_are_flagged_and_the_clean_control_is_silent(self) -> None:
        shapes = generated_shapes(self.catalogue)
        controls = planted_controls(self.catalogue)
        self.assertEqual(
            {item["id"] for item in controls},
            {"CONTROL-CLEAN", "CONTROL-COMPLETENESS", "CONTROL-IRI-SYNTAX",
             "CONTROL-TERM-EXISTENCE", "CONTROL-APPLICABILITY", "CONTROL-INTERNAL-SILENT"},
        )
        for control in controls:
            actual, _, _ = validate_document_shacl(
                control["document"], GraphFacts(control["graph"]), self.catalogue,
                shapes=shapes, meta_shacl=False,
            )
            self.assertEqual(actual, control["expected"], control["id"])
        self.assertTrue(any(item["expected"] for item in controls))

    def test_layers_three_and_four_follow_the_graph_not_the_oracle(self) -> None:
        # The oracle is handed a context that mentions and licenses everything;
        # SHACL, reading the graph, sees an empty graph and must say otherwise.
        graph = Graph()
        for control in planted_controls(self.catalogue):
            if control["id"] == "CONTROL-TERM-EXISTENCE":
                document = control["document"]
        actual, _, _ = validate_document_shacl(document, GraphFacts(graph), self.catalogue)
        layers = {item.layer for item in actual}
        self.assertTrue({"term_existence", "applicability"} <= layers)

    def test_sparql_facts_agree_with_the_oracle_on_the_same_graph(self) -> None:
        control = planted_controls(self.catalogue)[0]
        graph = control["graph"]
        facts, oracle = GraphFacts(graph), OracleContext(graph)
        cls = "https://control.example.test/class/pump"
        for value in (
            "https://control.example.test/company/flow", "https://control.example.test/company/other",
            "https://control.example.test/company/absent", "https://control.example.test/quality/flow",
        ):
            self.assertEqual(facts.mentioned(value), oracle.mentioned(value), value)
            self.assertEqual(facts.applicable(cls, value, "quality"), oracle.applicable(cls, value, "quality"), value)

    def test_iri_envelope_is_evaluated_by_the_pinned_engine(self) -> None:
        verdicts = shacl_pattern_verdicts(["https://example.test/x", "no scheme", "a:b<c"], self.catalogue)
        self.assertEqual(verdicts, [True, False, False])


class IriGenerationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.grammar = load_catalogue(CATALOGUE_PATH)["iri_generation"]

    def test_level_seven_is_drawn_from_the_corpus(self) -> None:
        corpus = ["https://a.example.test/1", "https://a.example.test/2", "urn:x:3"]
        values = list(generated_strings(7, 20, 5, self.grammar, corpus))
        # Twenty base strings, plus one nearby case after every tenth of them.
        self.assertEqual(len(values), 22)
        self.assertEqual(sum(value in corpus for value in values), 20)

    def test_level_seven_without_a_corpus_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            list(generated_strings(7, 3, 5, self.grammar))

    def test_generation_is_a_pure_function_of_the_seed(self) -> None:
        first = list(generated_strings(3, 50, 9, self.grammar))
        self.assertEqual(first, list(generated_strings(3, 50, 9, self.grammar)))
        self.assertNotEqual(first, list(generated_strings(3, 50, 10, self.grammar)))


class MetricTests(unittest.TestCase):
    @staticmethod
    def _row(incremental, actual) -> dict:
        return {
            "case_id": "c", "incremental_tuples": json.dumps([t.as_dict() for t in incremental]),
            "actual_tuples": json.dumps([t.as_dict() for t in actual]),
        }

    def test_a_wrong_severity_is_not_also_a_wrong_row(self) -> None:
        expected = _tuple("term_existence", severity="error")
        result = localisation_accuracy([self._row([expected], [_tuple("term_existence", severity="warning")])])
        self.assertEqual(result["row_localisation_accuracy"], 1.0)
        self.assertEqual(result["field_localisation_accuracy"], 1.0)
        self.assertEqual(result["severity_accuracy"], 0.0)
        self.assertEqual(result["deviations"][0]["failed_at"], "severity")

    def test_a_wrong_row_and_a_wrong_field_are_scored_at_their_own_stage(self) -> None:
        expected = _tuple("completeness", "internalName", "warning")
        wrong_row = localisation_accuracy([self._row([expected], [_tuple("completeness", "internalName", "warning", row="q9")])])
        self.assertEqual(wrong_row["row_localisation_accuracy"], 0.0)
        wrong_field = localisation_accuracy([self._row([expected], [_tuple("completeness", "dataType", "warning")])])
        self.assertEqual(wrong_field["row_localisation_accuracy"], 1.0)
        self.assertEqual(wrong_field["field_localisation_accuracy"], 0.0)

    def test_a_missed_violation_is_a_detection_matter_not_a_localisation_one(self) -> None:
        result = localisation_accuracy([self._row([_tuple("term_existence")], [])])
        self.assertEqual(result["detected_in_scope_violations"], 0)
        self.assertEqual(result["severity_accuracy"], 1.0)

    def test_removing_layer_three_downgrades_a_missing_term_instead_of_losing_it(self) -> None:
        error = _tuple("term_existence", "pcaUri", "error")
        warning = _tuple("applicability", "pcaUri", "warning")
        lost, downgraded = ablation_effect({error, warning}, {error, warning}, "term_existence")
        self.assertEqual((lost, downgraded), (0, 1))
        lost, downgraded = ablation_effect({error}, {error}, "term_existence")
        self.assertEqual((lost, downgraded), (1, 0))

    def test_boundary_behaviour_labels(self) -> None:
        up = {"term_existence": True, "applicability": True}
        down = {"term_existence": True, "applicability": False}
        self.assertEqual(boundary_behaviour(422, up, set(), set()), "http_422")
        self.assertEqual(boundary_behaviour(200, down, set(), set()), "applicability_unavailable")
        self.assertEqual(boundary_behaviour(200, up, set(), set()), "matches_oracle")
        self.assertEqual(boundary_behaviour(200, up, {1}, set()), "unregistered_behaviour")

    def test_stratified_sample_spreads_across_the_design(self) -> None:
        rows = [
            {"seed": str(seed), "condition": condition, "case_id": f"{seed}-{condition}-{index}"}
            for seed in range(10) for condition in ("C0", "C1", "C2", "C3", "C4") for index in range(40)
        ]
        sample = stratified_sample(rows, 100)
        self.assertEqual(len(sample), 100)
        self.assertEqual({row["seed"] for row in sample}, {str(seed) for seed in range(10)})
        self.assertEqual({row["condition"] for row in sample}, {"C0", "C1", "C2", "C3", "C4"})


class AvailabilityOracleTests(unittest.TestCase):
    def test_the_oracle_can_predict_incomplete(self) -> None:
        class_term = OntologyTerm("http://example.test/Class", "Class")
        quality = OntologyTerm("http://example.test/Quality", "Quality")
        case = TemplateCase(
            case_id="c", seed=1, class_uri=class_term.uri, class_label="Class",
            qualities=(quality,), activities=(),
        )
        graph = Graph()
        document = clean_document(case, _Oracle(graph))
        context = OracleContext.from_graphs(graph, combined_condition_graph((case,), "C1", 1))
        down = {"term_existence": False, "applicability": False}
        result = evaluate_document(document, context, down)
        self.assertEqual(result["overall_status"], "incomplete")
        self.assertFalse(any(item.layer in {"term_existence", "applicability"} for item in result["tuples"]))
        faulty = copy.deepcopy(document)
        faulty["sections"][0]["qualities"][0]["internalUri"] = "no scheme"
        self.assertEqual(evaluate_document(faulty, context, down)["overall_status"], "error")


class VerdictTests(unittest.TestCase):
    """Each supplemental study states its own verdict; claim_traceability combines them."""

    metrics = {"blind_spot_cases": 8, "blind_spot_silence_rate": 1.0}

    @staticmethod
    def _rows(*pairs) -> list[dict]:
        return [{"tuple_agreement": "False" if c else "True", "classification": c, "sampled_for": r} for c, r in pairs]

    def test_an_agreeing_differential_is_supported(self) -> None:
        verdict, detail = shacl_verdict(self._rows(("", "sample")), 0)
        self.assertEqual(verdict, "supported")
        self.assertEqual(detail["production_defects"], 0)

    def test_an_open_policy_question_is_partial_and_a_production_defect_is_not_supported(self) -> None:
        self.assertEqual(shacl_verdict(self._rows(("unregistered_policy_question", "sample")), 0)[0], "partially_supported")
        self.assertEqual(shacl_verdict(self._rows(("production_defect", "sample")), 0)[0], "not_supported")
        self.assertEqual(shacl_verdict(self._rows(("engine_failure", "sample")), 0)[0], "not_supported")

    def test_a_missing_differential_is_pending(self) -> None:
        self.assertEqual(shacl_verdict([], 0)[0], "pending")

    def test_every_primary_disagreement_needs_a_third_verdict(self) -> None:
        verdict, detail = shacl_verdict(self._rows(("shacl_encoding_difference", "primary_disagreement")), 3)
        self.assertEqual(detail["primary_disagreements_triaged"], 1)
        self.assertEqual(verdict, "partially_supported")
        verdict, _ = shacl_verdict(self._rows(("shacl_encoding_difference", "primary_disagreement")), 1)
        self.assertEqual(verdict, "supported")

    def test_a_triaged_oracle_defect_is_an_open_question_not_a_pass(self) -> None:
        verdict, detail = shacl_verdict(self._rows(("oracle_defect", "primary_disagreement")), 1)
        self.assertEqual(detail["primary_disagreement_triage"], {"oracle_defect": 1})
        self.assertEqual(verdict, "partially_supported")

    def test_a_confirmed_production_defect_in_the_primary_triage_is_not_supported(self) -> None:
        self.assertEqual(shacl_verdict(self._rows(("production_defect", "primary_disagreement")), 1)[0], "not_supported")

    def test_the_ablation_is_supported_only_when_complete_and_the_blind_spots_are_reported(self) -> None:
        complete = [{"record_type": "ablation"} for _ in range(20)]
        self.assertEqual(ablation_verdict(complete, self.metrics)[0], "supported")
        self.assertEqual(ablation_verdict(complete[:19], self.metrics)[0], "pending")
        self.assertEqual(ablation_verdict(complete, {})[0], "pending")
        self.assertEqual(ablation_verdict([], self.metrics)[0], "pending")


class ClaimTraceabilityVerdictTests(unittest.TestCase):
    """The three RO3 claims take their verdicts from their evidence files, as RO1 and RO2 do."""

    RO3_CLAIMS = {"C-RQ-VALIDATE", "C-RQ-SEVERITY", "C-RO3-LAYERS"}

    def _verdicts(self, files: dict) -> dict:
        import tempfile

        from validation.claim_traceability import compute_verdicts

        claims = json.loads((PACKAGE_ROOT / "config" / "claims.yaml").read_text(encoding="utf-8"))
        claims["claims"] = [item for item in claims["claims"] if item["id"] in self.RO3_CLAIMS]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for item in claims["claims"]:
                for relative in item["evidence_files"]:
                    path = root / relative
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text("{}" if relative.endswith(".json") else "x\n", encoding="utf-8")
            for relative, payload in files.items():
                (root / relative).write_text(json.dumps(payload), encoding="utf-8")
            compute_verdicts(claims, root)
        return {item["id"]: item["verdict"] for item in claims["claims"]}

    @staticmethod
    def _all_supported() -> dict:
        return {
            "ro3/metrics.json": {"verdict": "supported", "metrics": {"claim_verdicts": {
                "C-RQ-VALIDATE": "supported", "C-RQ-SEVERITY": "supported"}}},
            "ro3/shacl_differential.json": {"verdict": "supported"},
            "ro3/iri_differential.json": {"verdict": "supported"},
            "ro3/metamorphic.json": {"verdict": "supported"},
            "ro3/layer_ablation.json": {"verdict": "supported"},
            "ro3/fault_catalogue.json": {"verdict": "supported"},
        }

    def test_every_study_supported_supports_all_three_claims(self) -> None:
        self.assertEqual(self._verdicts(self._all_supported()), {
            "C-RQ-VALIDATE": "supported", "C-RQ-SEVERITY": "supported", "C-RO3-LAYERS": "supported"})

    def test_a_production_defect_in_the_differential_fails_only_the_validation_claim(self) -> None:
        files = self._all_supported()
        files["ro3/shacl_differential.json"] = {"verdict": "not_supported"}
        result = self._verdicts(files)
        self.assertEqual(result["C-RQ-VALIDATE"], "not_supported")
        self.assertEqual(result["C-RQ-SEVERITY"], "supported")
        self.assertEqual(result["C-RO3-LAYERS"], "supported")

    def test_an_open_differential_makes_the_validation_claim_partial(self) -> None:
        files = self._all_supported()
        files["ro3/shacl_differential.json"] = {"verdict": "partially_supported"}
        self.assertEqual(self._verdicts(files)["C-RQ-VALIDATE"], "partially_supported")

    def test_severity_follows_the_core_study_alone(self) -> None:
        files = self._all_supported()
        files["ro3/metrics.json"]["metrics"]["claim_verdicts"]["C-RQ-SEVERITY"] = "not_supported"
        result = self._verdicts(files)
        self.assertEqual(result["C-RQ-SEVERITY"], "not_supported")
        self.assertEqual(result["C-RQ-VALIDATE"], "supported")

    def test_an_incomplete_ablation_leaves_only_the_layers_claim_pending(self) -> None:
        files = self._all_supported()
        files["ro3/layer_ablation.json"] = {"verdict": "pending"}
        result = self._verdicts(files)
        self.assertEqual(result["C-RO3-LAYERS"], "pending")
        self.assertEqual(result["C-RQ-VALIDATE"], "supported")

    def test_a_study_that_has_not_run_leaves_its_claims_pending(self) -> None:
        import tempfile

        from validation.claim_traceability import compute_verdicts

        claims = json.loads((PACKAGE_ROOT / "config" / "claims.yaml").read_text(encoding="utf-8"))
        claims["claims"] = [item for item in claims["claims"] if item["id"] == "C-RQ-VALIDATE"]
        with tempfile.TemporaryDirectory() as directory:
            compute_verdicts(claims, Path(directory))
        self.assertEqual(claims["claims"][0]["verdict"], "pending")


class RunnerWiringTests(unittest.TestCase):
    def test_every_ro3_script_owns_a_registered_output_entry(self) -> None:
        scripts = sorted(path.name for path in PACKAGE_ROOT.glob("ro3_*.py"))
        self.assertTrue(scripts)
        for name in scripts:
            self.assertIn(name, SCRIPT_OUTPUTS, name)

    def test_the_declared_order_has_no_separate_verdict_step(self) -> None:
        text = (EVALUATION_ROOT / "run_validations.sh").read_text(encoding="utf-8")
        block = text[text.index("RO3_ORDER=("):].split(")")[0]
        names = [line.strip() for line in block.splitlines()[1:] if line.strip()]
        self.assertEqual(names[0], "ro3_validation_effectiveness.py")
        self.assertEqual(names[1], "ro3_metamorphic_relations.py")
        self.assertNotIn("ro3_verdict.py", names)
        self.assertFalse((PACKAGE_ROOT / "ro3_verdict.py").exists())
        self.assertIn("metrics.json", SCRIPT_REQUIRES["ro3_layer_ablation.py"])
        for study in ("ro3_layer_ablation.py", "ro3_shacl_differential.py"):
            self.assertTrue([item for item in SCRIPT_OUTPUTS[study] if item.endswith(".json")], study)


if __name__ == "__main__":
    unittest.main()


class StudyPathSmokeTests(unittest.TestCase):
    """Run the observation and metric code over a fake production that echoes the oracle."""

    def test_observe_and_calculate_metrics_run_end_to_end(self) -> None:
        from validation.ro3_validation_effectiveness import _observe, calculate_metrics

        catalogue = load_catalogue(CATALOGUE_PATH)
        class_term = OntologyTerm("http://example.test/Class", "Class")
        quality = OntologyTerm("http://example.test/Quality", "Quality")
        other = OntologyTerm("http://example.test/Other", "Other")
        case = TemplateCase(
            case_id="c", seed=1, class_uri=class_term.uri, class_label="Class",
            qualities=(quality,), activities=(),
        )
        population = OntologyPopulation(
            equipment_classes=(class_term,), qualities=(quality, other), activities=(), source_paths=(),
        )
        source = Graph()
        for term in (class_term, quality, other):
            source.add((URIRef(term.uri), RDF.type, RDFS.Resource))
        context = OracleContext.from_graphs(source, combined_condition_graph((case,), "C1", 1))
        document = clean_document(case, _Oracle(source))

        class Reply:
            status_code = 200

            def __init__(self, payload):
                self.payload, self.text = payload, ""

            def json(self):
                return self.payload

        class EchoClient:
            def _api_request(self, method, path, json=None):
                result = evaluate_document(json, context)
                layers = {name: {"violations": [], "available": True} for name in (
                    "completeness", "iri_syntax", "term_existence", "applicability")}
                for item in result["tuples"]:
                    layers[item.layer]["violations"].append(item.as_dict())
                return Reply({**layers, "overall_status": result["overall_status"]})

        operator = next(item for item in operators(catalogue) if item.id == "CMP-DTYPE")
        mutated, target = apply_operator(document, operator, "quality", population=population)
        baseline = evaluate_document(document, context)["tuples"]
        rows = [
            _observe(client=EchoClient(), document=document, context=context, case_id="clean", tier="clean",
                     seed=1, condition="C1"),
            _observe(client=EchoClient(), document=mutated, context=context, case_id="f", tier="single_fault",
                     seed=1, condition="C1", operator="CMP-DTYPE", row_type="quality",
                     target_field=target["field"], baseline=baseline),
            _observe(client=EchoClient(), document={}, context=context, case_id="b", tier="boundary",
                     seed=1, condition="C1", operator="EMPTY-REQUEST", row_type="section",
                     registered_behaviours=("http_422", "matches_oracle")),
        ]
        self.assertTrue(rows[1]["detected"])
        self.assertEqual(rows[2]["boundary_behaviour"], "matches_oracle")
        self.assertEqual(rows[2]["disagreement_classification"], "")
        metrics, coverage, verdict = calculate_metrics(rows, catalogue)
        self.assertEqual(metrics["severity_accuracy"], 1.0)
        self.assertEqual(metrics["row_localisation_accuracy"], 1.0)
        self.assertEqual(set(metrics["claim_verdicts"]), {"C-RQ-VALIDATE", "C-RQ-SEVERITY"})
        self.assertEqual(verdict, "pending")  # one case per cell is not a registered run
        self.assertIn("target_fields", coverage[0])


class TierBModelTests(unittest.TestCase):
    def setUp(self) -> None:
        self.catalogue = load_catalogue(CATALOGUE_PATH)

    def test_generator_and_independent_enumerator_agree_with_the_registered_counts(self) -> None:
        from validation.common import ro3_model_check
        from validation.common.ro3 import tier_b_exclusions_by_constraint, valid_layer_combinations

        interaction = self.catalogue["interaction_model"]
        generated = valid_layer_combinations(self.catalogue)
        independent = ro3_model_check.valid_combinations(self.catalogue)
        self.assertEqual(len(generated), interaction["tier_b_valid_combinations"])
        self.assertEqual(len(independent), interaction["tier_b_valid_combinations"])
        self.assertEqual(
            {frozenset(v for v in c if v != "NONE") for c in generated}, independent
        )
        self.assertEqual(
            tier_b_exclusions_by_constraint(self.catalogue), interaction["tier_b_exclusions_by_constraint"]
        )
        self.assertEqual(
            interaction["tier_b_raw_combinations_excluding_all_none"] - len(generated),
            interaction["tier_b_constraint_exclusions"],
        )

    def test_every_constraint_is_a_real_rule_and_c2_is_implied_by_c1(self) -> None:
        by_constraint = self.catalogue["interaction_model"]["tier_b_exclusions_by_constraint"]
        self.assertGreater(by_constraint["c1"], 0)
        self.assertGreater(by_constraint["c3"], 0)
        self.assertGreater(by_constraint["c4"], 0)
        self.assertEqual(by_constraint["c2"], 0)

    def test_placements_satisfy_the_constraints_and_reach_more_than_one_field(self) -> None:
        from validation.common.ro3 import (
            layer_combination_targets, valid_layer_combinations, violated_constraints,
        )

        by_id = {item.id: item for item in operators(self.catalogue)}
        reached: set[tuple[str, str]] = set()
        for index, combination in enumerate(valid_layer_combinations(self.catalogue)):
            placement = layer_combination_targets(self.catalogue, combination, index)
            placed = [(by_id[name], row, field) for name, (row, field) in placement.items()]
            self.assertEqual(violated_constraints(placed), set(), combination)
            reached.update((name, field) for name, (_, field) in placement.items())
        self.assertIn(("IRI-CHAR", "pcaUri"), reached)
        self.assertIn(("IRI-CHAR", "internalUri"), reached)

    def test_faults_that_can_only_share_a_row_or_field_cannot_be_combined(self) -> None:
        from validation.common.ro3 import feasible_placements

        by_id = {item.id: item for item in operators(self.catalogue)}
        self.assertTrue(feasible_placements([by_id["CMP-ROW"], by_id["CMP-NAME"]]))
        # One fault is quality-only and one activity-only, so a whole-row fault
        # has no row of its own left and would share a row with one of them.
        self.assertFalse(feasible_placements([by_id["CMP-ROW"], by_id["CMP-UNIT"], by_id["CMP-RTYPE"]]))
        self.assertFalse(feasible_placements([by_id["EXI-UNIT"], by_id["EXI-UNIT"]]))


class ConditionGraphTests(unittest.TestCase):
    @staticmethod
    def _cases(count: int = 6) -> list[TemplateCase]:
        return [
            TemplateCase(
                case_id=f"c{n}", seed=1, class_uri=f"http://example.test/C{n}", class_label=f"C{n}",
                qualities=(OntologyTerm(f"http://example.test/q{n}", f"Q{n}"),),
                activities=(OntologyTerm(f"http://example.test/a{n}", f"A{n}"),),
            )
            for n in range(count)
        ]

    @staticmethod
    def _restriction_for(graph: Graph, case: TemplateCase):
        """The (class, property) the restriction for the case's first quality now sits under."""
        target = URIRef(case.qualities[0].uri)
        for subject, _, restriction in graph.triples((None, RDFS.subClassOf, None)):
            if graph.value(restriction, OWL.someValuesFrom) == target:
                return str(subject), str(graph.value(restriction, OWL.onProperty))
        return None

    @staticmethod
    def _template(cases) -> Graph:
        from validation.common.ro1 import expected_graph

        graph = Graph()
        for case in cases:
            for triple in expected_graph(case):
                graph.add(triple)
        return graph

    def _restrictions(self, graph: Graph) -> int:
        return sum(1 for _ in graph.subjects(RDF.type, OWL.Restriction))

    def test_c0_installs_nothing_and_c1_installs_the_whole_template(self) -> None:
        cases = self._cases(6)
        template = self._template(cases)
        self.assertEqual(len(combined_condition_graph(cases, "C0", 1, template=template)), 0)
        self.assertEqual(set(combined_condition_graph(cases, "C1", 1, template=template)), set(template))

    def test_c2_keeps_the_module_but_no_restriction(self) -> None:
        cases = self._cases(6)
        template = self._template(cases)
        template.add((URIRef("http://example.test/module"), RDF.type, OWL.Ontology))
        graph = combined_condition_graph(cases, "C2", 1, template=template)
        self.assertGreater(self._restrictions(template), 0)
        self.assertEqual(self._restrictions(graph), 0)
        self.assertGreater(len(graph), 0)
        self.assertEqual(
            set(graph.subjects(RDF.type, OWL.Ontology)), set(template.subjects(RDF.type, OWL.Ontology)),
        )

    def test_c3_keeps_a_seeded_part_of_the_restrictions_and_is_reproducible(self) -> None:
        cases = self._cases(40)
        template = self._template(cases)
        first = combined_condition_graph(cases, "C3", 7, template=template)
        again = combined_condition_graph(cases, "C3", 7, template=template)
        other = combined_condition_graph(cases, "C3", 8, template=template)
        kept, total = self._restrictions(first), self._restrictions(template)
        self.assertTrue(0 < kept < total)
        self.assertEqual(self._restrictions(again), kept)
        self.assertNotEqual(
            {self._restriction_for(first, case) for case in cases},
            {self._restriction_for(other, case) for case in cases},
        )

    def test_c4_cycles_all_three_conflicts(self) -> None:
        cases = self._cases(6)
        graph = combined_condition_graph(cases, "C4", 1, template=self._template(cases))
        self.assertEqual(self._restrictions(graph), self._restrictions(self._template(cases)))
        seen = set()
        for index, case in enumerate(cases):
            subject, prop = self._restriction_for(graph, case)
            seen.add((index % 3, subject == case.class_uri, prop == HAS_QUALITY))
        self.assertIn((0, False, True), seen)   # wrong class, right property
        self.assertIn((1, True, False), seen)   # right class, wrong property
        self.assertIn((2, False, False), seen)  # both wrong

    def test_the_wrong_class_is_never_a_superclass(self) -> None:
        cases = self._cases(5)
        parents = {cases[0].class_uri: {cases[1].class_uri}}
        graph = combined_condition_graph(
            cases, "C4", 1, template=self._template(cases), superclasses=lambda uri: parents.get(uri, set()),
        )
        subject, _ = self._restriction_for(graph, cases[0])
        self.assertNotEqual(subject, cases[1].class_uri)


class ControlRuleTests(unittest.TestCase):
    def test_control_builders_read_their_registered_rules(self) -> None:
        from validation.ro3_validation_effectiveness import _blind_spot, _boundary_control, _positive_control

        catalogue = load_catalogue(CATALOGUE_PATH)
        row = {"id": "q", "pcaUri": "http://a.test/p", "uom": "http://a.test/u", "internalUri": "https://x.test/i",
               "internalName": "n", "dataType": "xsd:decimal"}
        document = {"sections": [
            {"id": "s", "pcaClass": {"pcaUri": "http://a.test/c"}, "qualities": [row], "activities": []}
        ]}
        control = next(item for item in catalogue["positive_controls"] if item["id"] == "PC-URN")
        built = _positive_control(document, control, "quality")
        self.assertEqual(built["sections"][0]["qualities"][0]["internalUri"], "urn:company:value")
        changed = {**control, "rule": {"field": "internalUri", "value": "urn:other:value"}}
        built = _positive_control(document, changed, "quality")
        self.assertEqual(built["sections"][0]["qualities"][0]["internalUri"], "urn:other:value")
        sentinel = next(item for item in catalogue["positive_controls"] if item["id"] == "PC-SENTINEL")
        self.assertEqual(sentinel["rule"]["values"], ["-", ""])
        built = _positive_control(document, sentinel, "quality", 1)
        self.assertEqual(built["sections"][0]["qualities"][0]["uom"], "")
        dtype = next(item for item in catalogue["blind_spots"] if item["id"] == "SEM-DTYPE")
        built = _blind_spot(document, dtype, None, None)
        self.assertEqual(built["sections"][0]["qualities"][0]["dataType"], "definitely-not-a-data-type")
        boundary = {item["id"]: item for item in catalogue["boundary_controls"]}
        self.assertEqual(_boundary_control(document, boundary["EMPTY-REQUEST"]), {})
        self.assertEqual(_boundary_control(document, boundary["EMPTY-SECTIONS"])["sections"], [])
        self.assertIsNone(_boundary_control(document, boundary["NO-CLASS"])["sections"][0]["pcaClass"])
        malformed = _boundary_control(document, boundary["MALFORMED-CLASS"])
        self.assertEqual(malformed["sections"][0]["pcaClass"]["pcaUri"], "not a legal class IRI")

    def test_a_control_without_a_rule_is_refused(self) -> None:
        for key in ("positive_controls", "blind_spots", "boundary_controls"):
            broken = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))
            del broken[key][0]["rule"]
            with self.assertRaises(Ro3Error, msg=key):
                validate_catalogue(broken)


class GrammarTests(unittest.TestCase):
    def setUp(self) -> None:
        self.grammar = load_catalogue(CATALOGUE_PATH)["iri_generation"]

    def test_expansion_follows_the_registered_grammar_and_is_deterministic(self) -> None:
        import random

        from validation.common.ro3 import expand_grammar

        grammar = self.grammar["level_three_grammar"]
        first = [expand_grammar(grammar, "IRI", random.Random(3)) for _ in range(3)]
        again = [expand_grammar(grammar, "IRI", random.Random(3)) for _ in range(3)]
        self.assertEqual(first, again)
        schemes = tuple(grammar["lists"]["hierarchical_schemes"] + grammar["lists"]["opaque_schemes"])
        rng = random.Random(1)
        for _ in range(200):
            self.assertTrue(expand_grammar(grammar, "IRI", rng).startswith(schemes))

    def test_registered_weights_decide_the_mix(self) -> None:
        import random

        from validation.common.ro3 import expand_grammar

        grammar = self.grammar["level_three_grammar"]
        rng = random.Random(7)
        values = [expand_grammar(grammar, "IRI", rng) for _ in range(3000)]
        opaque = sum(value.startswith(("urn:", "doi:")) for value in values) / len(values)
        self.assertAlmostEqual(opaque, 2 / 6, delta=0.04)

    def test_a_broken_grammar_is_refused(self) -> None:
        from validation.common.ro3 import check_grammar

        for mutate in (
            lambda g: g["productions"]["IRI"][0].update(weight=0),
            lambda g: g["productions"]["IRI"][0].update(symbols=["nowhere"]),
            lambda g: g["productions"]["opaque"][0].update(symbols=["@missing"]),
        ):
            broken = copy.deepcopy(self.grammar["level_three_grammar"])
            mutate(broken)
            with self.assertRaises(Ro3Error):
                check_grammar(broken)

    def test_nearby_cases_are_additional_and_use_all_three_operations(self) -> None:
        import random

        from validation.ro3_iri_differential import nearby_case

        values = list(generated_strings(3, 60, 4, self.grammar))
        self.assertEqual(len(values), 66)
        rng = random.Random(0)
        results = {op: nearby_case("abcdef", rng, op) for op in ("delete", "insert", "substitute")}
        self.assertEqual(len(results["delete"]), 5)
        self.assertEqual(len(results["insert"]), 7)
        self.assertEqual(len(results["substitute"]), 6)
        self.assertNotEqual(results["substitute"], "abcdef")


class StudyLogicTests(unittest.TestCase):
    def test_the_field_by_layer_matrix_covers_every_registered_operator_field(self) -> None:
        from validation.common.ro3 import field_layer_matrix

        matrix = {row["field"]: row for row in field_layer_matrix()}
        catalogue = load_catalogue(CATALOGUE_PATH)
        for operator in operators(catalogue):
            for row_type in operator.rows:
                for field in operator.fields:
                    if field == "row":
                        continue
                    name = "section.pcaClass.pcaUri" if row_type == "section" else f"{row_type}.{field}"
                    self.assertTrue(matrix[name][operator.layer], (operator.id, name))

    def test_a_changed_expectation_after_the_freeze_is_refused(self) -> None:
        from validation.ro3_validation_effectiveness import _observe

        class_term = OntologyTerm("http://example.test/Class", "Class")
        case = TemplateCase(case_id="c", seed=1, class_uri=class_term.uri, class_label="C",
                            qualities=(), activities=())
        graph = Graph()
        context = OracleContext.from_graphs(graph)
        document = clean_document(case, _Oracle(graph))
        with self.assertRaises(RuntimeError):
            _observe(
                client=None, document=document, context=context, case_id="c", tier="clean", seed=1,
                condition="C1", frozen_expected={_tuple("completeness")},
            )

    def test_coupling_misses_name_the_constituent_and_neutral_share_is_reported(self) -> None:
        from validation.ro3_validation_effectiveness import calculate_metrics

        catalogue = load_catalogue(CATALOGUE_PATH)
        document = {"sections": [
            {"id": "s", "pcaClass": {"pcaUri": "http://a.test/c"}, "qualities": [], "activities": []}
        ]}
        incremental = [
            _tuple("completeness", "internalName", "warning").as_dict(),
            _tuple("iri_syntax", "internalUri", "error").as_dict(),
        ]

        def row(case_id, tier, operator, actual, neutral=False, detected=True):
            return {
                "case_id": case_id, "tier": tier, "seed": 1, "condition": "C1", "operator": operator,
                "row_type": "quality", "document_shape": 1, "target_field": "internalName",
                "manifest_sha256": "", "expected_tuples": json.dumps(incremental),
                "actual_tuples": json.dumps(actual), "incremental_tuples": json.dumps(incremental),
                "missing_tuples": "[]", "unexpected_tuples": "[]", "expected_status": "error",
                "actual_status": "error", "status_correct": True, "detected": detected, "neutral": neutral,
                "term_available": True, "applicability_available": True, "http_status": 200,
                "elapsed_ms": 1, "server_error": "", "document_json": json.dumps(document),
                "disagreement_classification": "", "boundary_behaviour": "",
            }

        rows = [
            row("a1", "single_fault", "CMP-NAME", incremental[:1]),
            row("a2", "single_fault", "IRI-CHAR", incremental[1:]),
            row("a3", "single_fault", "IRI-CHAR", [], neutral=True),
            row("b1", "tier_b", "CMP-NAME+IRI-CHAR", incremental[:1], detected=False),
        ]
        metrics, coverage, _ = calculate_metrics(rows, catalogue)
        self.assertEqual([item["constituent"] for item in metrics["coupling_misses"]], ["IRI-CHAR"])
        self.assertEqual(metrics["neutral_by_tier"]["single_fault"], {"cases": 3, "neutral": 1})
        shares = {item["operator"]: item["neutral_share"] for item in coverage if item["tier"] == "A"}
        self.assertEqual(shares["IRI-CHAR"], 0.5)

    def test_pinned_shacl_engine_is_checked_at_run_time(self) -> None:
        from validation.ro3_shacl_differential import assert_pinned_engine

        self.assertEqual(assert_pinned_engine(), "0.25.0")

    def test_shacl_progress_reports_start_intervals_and_completion(self) -> None:
        from validation.ro3_shacl_differential import should_report_progress

        self.assertTrue(should_report_progress(1, 250))
        self.assertFalse(should_report_progress(99, 250))
        self.assertTrue(should_report_progress(100, 250))
        self.assertTrue(should_report_progress(250, 250))

    def test_shacl_progress_line_exposes_work_and_rate(self) -> None:
        from validation.ro3_shacl_differential import progress_line

        self.assertEqual(
            progress_line(100, 250, 96, 3, 1, 2, 20.0),
            "100/250 cases processed; 96 exact, 3 disagreements, 1 failures, "
            "2 reduced (5.0 cases/s)",
        )


class PlannedOutputTraceabilityTests(unittest.TestCase):
    def test_a_claim_reports_planned_outputs_its_studies_never_produced(self) -> None:
        from validation.claim_traceability import build_report

        claims = json.loads((PACKAGE_ROOT / "config" / "claims.yaml").read_text(encoding="utf-8"))
        missing_root = PACKAGE_ROOT / "__missing_planned_outputs_test__"
        self.assertFalse(missing_root.exists())
        report = build_report(
            claims, missing_root, None, {"E-RO3": {"ro3/metamorphic.json", "ro3/metrics.json"}}
        )
        row = next(item for item in report["claims"] if item["claim_id"] == "C-RQ-VALIDATE")
        self.assertEqual(row["planned_outputs_not_produced"], ["ro3/metamorphic.json", "ro3/metrics.json"])
        self.assertEqual(report["strict_scope"]["counts"]["missing_planned_outputs"], 2)


class PinnedPythonArtifactTests(unittest.TestCase):
    def test_exact_installed_version_is_still_reinstalled_from_verified_wheel(self) -> None:
        from validation import bootstrap_tools

        wheel = Path("verified-pyshacl.whl").resolve()
        artifact = {"filename": wheel.name, "sha256": "0" * 64}
        with (
            mock.patch.object(bootstrap_tools.importlib.metadata, "version", return_value="0.25.0"),
            mock.patch.object(bootstrap_tools, "ensure_pip") as ensure_pip,
            mock.patch.object(bootstrap_tools, "ensure_python_artifact", return_value=wheel) as ensure_artifact,
            mock.patch.object(bootstrap_tools, "run") as run,
        ):
            installed = bootstrap_tools.ensure_packages(
                {"pyshacl": "0.25.0"}, {"pyshacl": artifact}
            )

        self.assertEqual(installed, {"pyshacl": "0.25.0"})
        ensure_pip.assert_called_once_with()
        ensure_artifact.assert_called_once_with("pyshacl", "pyshacl==0.25.0", artifact)
        run.assert_called_once_with(
            [sys.executable, "-m", "pip", "install", "--force-reinstall", "--no-deps", str(wheel)],
            timeout=900,
        )


class BootstrapReinstallTests(unittest.TestCase):
    """The bootstrap reinstalls a pinned wheel only when the installed files differ, and one run at a time."""

    @staticmethod
    def _wheel(directory: Path, files: dict) -> Path:
        import zipfile

        wheel = directory / "demo-1.0-py3-none-any.whl"
        with zipfile.ZipFile(wheel, "w") as archive:
            for name, content in files.items():
                archive.writestr(name, content)
        return wheel

    @staticmethod
    def _distribution(site: Path):
        return mock.Mock(locate_file=lambda name: site / name)

    def _check(self, installed_files: dict, wheel_files: dict) -> bool:
        import tempfile

        from validation import bootstrap_tools

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            site = root / "site"
            for name, content in installed_files.items():
                target = site / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content.encode("utf-8"))
            wheel = self._wheel(root, wheel_files)
            with mock.patch.object(bootstrap_tools.importlib.metadata, "distribution", return_value=self._distribution(site)):
                return bootstrap_tools.installed_matches_wheel("demo", wheel)

    def test_identical_files_need_no_reinstall(self) -> None:
        files = {"demo/__init__.py": "x = 1\n", "demo-1.0.dist-info/METADATA": "Name: demo\n"}
        wheel = dict(files)
        wheel["demo-1.0.dist-info/RECORD"] = "recorded elsewhere\n"
        wheel["demo-1.0.data/scripts/demo"] = "script\n"
        self.assertTrue(self._check(files, wheel))

    def test_a_modified_or_missing_file_forces_the_reinstall(self) -> None:
        wheel = {"demo/__init__.py": "x = 1\n", "demo/core.py": "y = 2\n"}
        self.assertFalse(self._check({"demo/__init__.py": "x = 1\n"}, wheel))
        self.assertFalse(self._check({"demo/__init__.py": "x = 99\n", "demo/core.py": "y = 2\n"}, wheel))

    def test_a_package_that_is_not_installed_forces_the_reinstall(self) -> None:
        import tempfile

        from validation import bootstrap_tools

        with tempfile.TemporaryDirectory() as directory:
            wheel = self._wheel(Path(directory), {"demo/__init__.py": "x\n"})
            with mock.patch.object(
                bootstrap_tools.importlib.metadata, "distribution",
                side_effect=bootstrap_tools.importlib.metadata.PackageNotFoundError("demo"),
            ):
                self.assertFalse(bootstrap_tools.installed_matches_wheel("demo", wheel))

    def test_a_matching_installation_is_not_reinstalled(self) -> None:
        from validation import bootstrap_tools

        wheel = Path("verified-pyshacl.whl").resolve()
        artifact = {"filename": wheel.name, "sha256": "0" * 64}
        with (
            mock.patch.object(bootstrap_tools.importlib.metadata, "version", return_value="0.25.0"),
            mock.patch.object(bootstrap_tools, "ensure_pip"),
            mock.patch.object(bootstrap_tools, "ensure_python_artifact", return_value=wheel),
            mock.patch.object(bootstrap_tools, "installed_matches_wheel", return_value=True),
            mock.patch.object(bootstrap_tools, "run") as run,
        ):
            installed = bootstrap_tools.ensure_packages({"pyshacl": "0.25.0"}, {"pyshacl": artifact})
        self.assertEqual(installed, {"pyshacl": "0.25.0"})
        run.assert_not_called()
        self.assertIn("not reinstalled", bootstrap_tools.INSTALL_ACTIONS["pyshacl"])

    def test_only_one_run_holds_the_install_lock_at_a_time(self) -> None:
        import tempfile

        from validation import bootstrap_tools

        with tempfile.TemporaryDirectory() as directory:
            lock = Path(directory) / "bootstrap.lock"
            with bootstrap_tools.exclusive_lock(lock, timeout=5):
                with self.assertRaises(TimeoutError):
                    with bootstrap_tools.exclusive_lock(lock, timeout=1):
                        pass
            with bootstrap_tools.exclusive_lock(lock, timeout=5):
                pass


class ProgressTests(unittest.TestCase):
    def test_234_classes_split_into_four_47s_and_one_46(self) -> None:
        from validation.ro3_validation_effectiveness import split_class_shards

        shards = split_class_shards(list(range(234)), 5)
        self.assertEqual([len(shard) for shard in shards], [47, 47, 47, 47, 46])
        self.assertEqual([value for shard in shards for value in shard], list(range(234)))

    def test_parallel_prefix_and_requested_progress_format(self) -> None:
        from validation.ro3_validation_effectiveness import ParallelProgress, progress_line

        severities = {
            "completeness": "warning", "iri_syntax": "error",
            "term_existence": "error", "applicability": "warning",
        }
        counter = {
            "completeness": {"warning": 6480, "error": 0},
            "iri_syntax": {"warning": 0, "error": 7245},
            "term_existence": {"warning": 0, "error": 13408},
            "applicability": {"warning": 32165, "error": 0},
        }
        self.assertEqual(
            progress_line(12500, 55260, counter, severities),
            "RO3 validation effectiveness: 12500/55260: 6480 warnings in completeness, "
            "7245 errors in IRI syntax, 13408 errors in term existence, "
            "32165 warnings in class-property applicability",
        )
        progress = ParallelProgress(1, severities, interval=1)
        with mock.patch("builtins.print") as printed:
            progress.record(2, {"actual_tuples": "[]"})
        self.assertTrue(printed.call_args.args[0].startswith("[2] RO3 validation effectiveness: 1/1:"))

    def test_progress_reports_every_hundred_and_at_the_end(self) -> None:
        from validation.ro3_validation_effectiveness import should_report_progress

        self.assertTrue(should_report_progress(100, 23985))
        self.assertTrue(should_report_progress(500, 23985))
        self.assertFalse(should_report_progress(99, 23985))
        self.assertFalse(should_report_progress(501, 23985))
        self.assertTrue(should_report_progress(23985, 23985))

    def test_planned_total_is_the_registered_runs_per_condition_breakdown(self) -> None:
        from validation.ro3_validation_effectiveness import planned_case_count

        catalogue = load_catalogue(CATALOGUE_PATH)
        per_seed = int(catalogue["sampling"]["cases_per_seed_per_cell"])
        self.assertEqual(per_seed, 1)
        breakdown = {
            "clean documents": 234 * 10,
            "combinations (tier B)": 807,
            "shape tests (tier C)": 13 * 10,
            "positive controls": 23 * 10,
            "blind spots": 6 * 10,
            "boundary controls": 4 * 10,
            "single mistakes": 66 * per_seed * 10,
            "mixed-address control": 1 * 10,
        }
        self.assertEqual(sum(breakdown.values()), 4277)
        self.assertEqual(planned_case_count(catalogue, [234] * 10, per_seed), 4277 * 5)
        self.assertEqual(4277 * 5, 21385)

    def test_planned_total_grows_with_the_cases_per_cell(self) -> None:
        from validation.ro3_validation_effectiveness import planned_case_count

        catalogue = load_catalogue(CATALOGUE_PATH)
        small = planned_case_count(catalogue, [234] * 10, 1)
        large = planned_case_count(catalogue, [234] * 10, 10)
        self.assertEqual(large - small, 66 * 9 * 10 * 5)

    def test_a_malformed_iri_is_not_looked_up_for_mention_only(self) -> None:
        from validation.common.ro3_oracle import OracleContext as Context

        class Strict(Context):
            def mentioned(self, value):
                assert is_rfc3987_iri(value), value
                return super().mentioned(value)

        document = {"sections": [{"id": "s", "pcaClass": None, "activities": [], "qualities": [
            {"id": "q", "pcaUri": "no scheme", "internalUri": "no scheme", "uom": "-", "internalName": "n",
             "internalUnit": "u", "dataType": "xsd:string"}]}]}
        evaluate_document(document, Strict(Graph()))


class ProgressLogTests(unittest.TestCase):
    def test_progress_line_shows_each_check_at_its_own_severity(self) -> None:
        from validation.ro3_validation_effectiveness import progress_line, violation_counter

        severities = layer_severity_map(load_catalogue(CATALOGUE_PATH))
        self.assertEqual(severities, {
            "completeness": "warning", "iri_syntax": "error",
            "term_existence": "error", "applicability": "warning",
        })
        counter = violation_counter()
        counter["completeness"]["warning"] = 180
        counter["iri_syntax"]["error"] = 86
        counter["term_existence"]["error"] = 1230
        counter["applicability"]["warning"] = 1230
        self.assertEqual(
            progress_line(500, 55260, counter, severities),
            "RO3 validation effectiveness: 500/55260: 180 warnings in completeness, "
            "86 errors in IRI syntax, 1230 errors in term existence, "
            "1230 warnings in class-property applicability",
        )

    def test_a_report_at_an_unregistered_severity_is_named_not_hidden(self) -> None:
        from validation.ro3_validation_effectiveness import count_violations, progress_line, violation_counter

        severities = layer_severity_map(load_catalogue(CATALOGUE_PATH))
        counter = violation_counter()
        count_violations(counter, json.dumps([_tuple("iri_syntax", "internalUri", "warning").as_dict()]))
        self.assertTrue(progress_line(5, 10, counter, severities).endswith("1 at an unregistered severity"))

    def test_violations_are_counted_by_layer_and_severity(self) -> None:
        from validation.ro3_validation_effectiveness import count_violations, violation_counter

        counter = violation_counter()
        count_violations(counter, json.dumps([
            _tuple("iri_syntax", "internalUri", "error").as_dict(),
            _tuple("completeness", "dataType", "warning").as_dict(),
            _tuple("completeness", "internalName", "warning").as_dict(),
        ]))
        self.assertEqual(counter["completeness"], {"warning": 2, "error": 0})
        self.assertEqual(counter["iri_syntax"], {"warning": 0, "error": 1})

    def test_the_invalid_uri_warning_is_removed_from_the_log_and_counted(self) -> None:
        import logging

        from validation.ro3_validation_effectiveness import INVALID_URI_WARNINGS

        before = INVALID_URI_WARNINGS.count
        with self.assertNoLogs("rdflib.term", level="WARNING"):
            URIRef("no scheme at all")
        self.assertEqual(INVALID_URI_WARNINGS.count, before + 1)


class LoginRetryAndDropBudgetTests(unittest.TestCase):
    @staticmethod
    def _client(session):
        from types import SimpleNamespace  # noqa: F401
        from validation.common.ro1_api import Ro1ApiClient

        client = object.__new__(Ro1ApiClient)
        client.api_url = "http://localhost:8000"
        client.timeout = 60.0
        client.session = session
        client.token = client.refresh_token = None
        client._token_expires_at = client._refresh_expires_at = None
        client._fixture_account = {"email": "u@example.test", "password": "x", "role": "user"}
        client._fixture_role = "user"
        client.login_count = 0
        client.token_refresh_count = 0
        return client

    def test_login_is_retried_after_a_timeout_and_after_a_5xx(self) -> None:
        import os
        from types import SimpleNamespace
        from unittest import mock

        import requests

        replies = [
            requests.ReadTimeout("slow"),
            SimpleNamespace(status_code=503, raise_for_status=lambda: None, json=lambda: {}),
            SimpleNamespace(
                status_code=200, raise_for_status=lambda: None,
                json=lambda: {"access_token": "a", "refresh_token": "r", "expires_in": 3600},
            ),
        ]

        class Session:
            calls = 0

            def post(self, *_a, **_k):
                Session.calls += 1
                reply = replies.pop(0)
                if isinstance(reply, Exception):
                    raise reply
                return reply

        client = self._client(Session())
        client._store_tokens = lambda payload: setattr(client, "token", payload["access_token"])
        with mock.patch.dict(os.environ, {"ARROWMAPPER_VALIDATION_LOGIN_RETRIES": "4"}), \
                mock.patch("validation.common.ro1_api.time.sleep"):
            client._login_fixture("user")
        self.assertEqual(Session.calls, 3)
        self.assertEqual(client.token, "a")
        self.assertEqual(client.login_count, 1)

    def test_a_refused_login_is_not_retried(self) -> None:
        import os
        from types import SimpleNamespace
        from unittest import mock

        import requests

        class Session:
            calls = 0

            def post(self, *_a, **_k):
                Session.calls += 1

                def refuse():
                    raise requests.HTTPError("401")

                return SimpleNamespace(status_code=401, raise_for_status=refuse)

        client = self._client(Session())
        with mock.patch.dict(os.environ, {"ARROWMAPPER_VALIDATION_LOGIN_RETRIES": "4"}), \
                mock.patch("validation.common.ro1_api.time.sleep"):
            with self.assertRaises(requests.HTTPError):
                client._login_fixture("user")
        self.assertEqual(Session.calls, 1)

    def test_a_login_that_never_answers_names_the_attempts(self) -> None:
        import os
        from unittest import mock

        import requests

        from validation.common.ro1_api import Ro1Error

        class Session:
            def post(self, *_a, **_k):
                raise requests.ConnectionError("down")

        client = self._client(Session())
        with mock.patch.dict(os.environ, {"ARROWMAPPER_VALIDATION_LOGIN_RETRIES": "3"}), \
                mock.patch("validation.common.ro1_api.time.sleep"):
            with self.assertRaisesRegex(Ro1Error, "after 3 attempts"):
                client._login_fixture("user")

    def test_a_drop_gets_a_longer_budget_than_a_query_and_it_can_be_raised(self) -> None:
        import os
        from types import SimpleNamespace
        from unittest import mock

        from validation.common.ro1_api import Ro1ApiClient

        seen = []

        class Session:
            def post(self, *_a, timeout, **_k):
                seen.append(timeout)
                return SimpleNamespace(status_code=204, text="")

        client = object.__new__(Ro1ApiClient)
        client.timeout = 60.0
        client.session = Session()
        client.graphdb_url = "http://localhost:7300"
        client.repository = "pca_rdl_validation_test"
        client.drop_graph("urn:arrowmapper:validation:ro3:101:C0")
        with mock.patch.dict(os.environ, {"ARROWMAPPER_VALIDATION_DROP_TIMEOUT": "1500"}):
            client.drop_graph("urn:arrowmapper:validation:ro3:101:C0")
        self.assertEqual(seen, [900.0, 1500.0])


class ExactFillerApplicabilityTests(unittest.TestCase):
    """Class restrictions are inherited, but their selected fillers stay exact."""

    CLASS = "http://example.test/Class"
    PARENT = "http://example.test/ParentClass"
    SPECIFIC = "http://example.test/SpecificActivity"
    GENERAL = "http://example.test/GeneralActivity"
    UNRELATED = "http://example.test/UnrelatedActivity"

    def _graph(self) -> Graph:
        from validation.common.ro1 import PARTICIPANT_IN

        graph = Graph()
        restriction = BNode()
        # The restriction sits on a named superclass, and its filler has a parent.
        graph.add((URIRef(self.CLASS), RDFS.subClassOf, URIRef(self.PARENT)))
        graph.add((URIRef(self.PARENT), RDFS.subClassOf, restriction))
        graph.add((restriction, RDF.type, OWL.Restriction))
        graph.add((restriction, OWL.onProperty, URIRef(PARTICIPANT_IN)))
        graph.add((restriction, OWL.someValuesFrom, URIRef(self.SPECIFIC)))
        graph.add((URIRef(self.SPECIFIC), RDFS.subClassOf, URIRef(self.GENERAL)))
        graph.add((URIRef(self.UNRELATED), RDF.type, OWL.Class))
        return graph

    def test_the_oracle_inherits_an_exact_filler_from_a_named_superclass(self) -> None:
        context = OracleContext(self._graph())
        self.assertTrue(context.applicable(self.CLASS, self.SPECIFIC, "activity"))

    def test_broader_narrower_and_unrelated_fillers_are_not_licensed(self) -> None:
        graph = self._graph()
        narrower = "http://example.test/Narrower"
        graph.add((URIRef(narrower), RDFS.subClassOf, URIRef(self.SPECIFIC)))
        context = OracleContext(graph)
        for filler in (self.GENERAL, narrower, self.UNRELATED):
            with self.subTest(filler=filler):
                self.assertFalse(context.applicable(self.CLASS, filler, "activity"))

    def test_the_shacl_facts_agree_with_the_oracle(self) -> None:
        graph = self._graph()
        oracle = OracleContext(graph)
        facts = GraphFacts(graph)
        narrower = "http://example.test/Narrower"
        graph.add((URIRef(narrower), RDFS.subClassOf, URIRef(self.SPECIFIC)))
        for filler in (self.SPECIFIC, self.GENERAL, narrower, self.UNRELATED):
            with self.subTest(filler=filler):
                self.assertEqual(
                    facts.applicable(self.CLASS, filler, "activity"),
                    oracle.applicable(self.CLASS, filler, "activity"),
                )


class SeparatedApplicabilityQueryTests(unittest.TestCase):
    """The licence check asks its cheap condition first; it must give the single-pattern answer."""

    EX = "http://example.test/"

    @staticmethod
    def single_pattern_answer(graph: Graph, class_uri: str, value: str, row_type: str) -> bool:
        """The registered reading as one pattern per branch, the way it was first written."""
        from validation.common.ro1 import PARTICIPANT_IN

        predicate = HAS_QUALITY if row_type == "quality" else PARTICIPANT_IN
        sub = "<http://www.w3.org/2000/01/rdf-schema#subClassOf>"
        owl = "http://www.w3.org/2002/07/owl#"
        head = f"<{class_uri}> {sub}* ?ancestor . ?ancestor {sub} ?restriction . ?restriction a <{owl}Restriction> ; <{owl}onProperty> <{predicate}> ; "
        if bool(graph.query(f"ASK {{ {head}<{owl}someValuesFrom> <{value}> . }}").askAnswer):
            return True
        return bool(graph.query(
            f"ASK {{ {head}<{owl}someValuesFrom> ?declared . ?declared {sub}* <{value}> . "
            f"?other a <{owl}Restriction> ; <{owl}onProperty> <{predicate}> ; <{owl}someValuesFrom> <{value}> . }}"
        ).askAnswer)

    def graph(self) -> Graph:
        graph = Graph()
        ex = lambda name: URIRef(self.EX + name)  # noqa: E731

        def restrict(owner: str, filler: str, predicate: str = HAS_QUALITY) -> None:
            node = BNode()
            graph.add((ex(owner), RDFS.subClassOf, node))
            graph.add((node, RDF.type, OWL.Restriction))
            graph.add((node, OWL.onProperty, URIRef(predicate)))
            graph.add((node, OWL.someValuesFrom, ex(filler)))

        graph.add((ex("Pump"), RDFS.subClassOf, ex("Machine")))
        graph.add((ex("Machine"), RDFS.subClassOf, ex("Thing")))
        graph.add((ex("GaugePressure"), RDFS.subClassOf, ex("Pressure")))
        graph.add((ex("AbsolutePressure"), RDFS.subClassOf, ex("GaugePressure")))
        restrict("Machine", "GaugePressure")      # declared on a superclass, narrower than Pressure
        restrict("Pump", "Voltage")               # declared directly
        restrict("Tank", "Pressure")              # names Pressure, on another class
        restrict("Tank", "Temperature")           # names a filler no Pump ancestor reaches
        restrict("Tank", "Flow", predicate="http://rds.posccaesar.org/ontology/lis14/rdl/participantIn")
        return graph

    def test_every_class_and_filler_gets_the_single_pattern_answer(self) -> None:
        graph = self.graph()
        facts = GraphFacts(graph)
        classes = ["Pump", "Machine", "Thing", "Tank", "Unknown"]
        fillers = ["Pressure", "GaugePressure", "AbsolutePressure", "Voltage", "Temperature", "Flow", "Missing"]
        seen = set()
        for class_name in classes:
            for filler in fillers:
                for row_type in ("quality", "activity"):
                    with self.subTest(cls=class_name, filler=filler, row_type=row_type):
                        args = (self.EX + class_name, self.EX + filler, row_type)
                        expected = self.single_pattern_answer(graph, *args)
                        self.assertEqual(facts.applicable(*args), expected)
                        seen.add(expected)
        self.assertEqual(seen, {True, False})

    def test_the_four_kinds_of_answer_are_all_exercised(self) -> None:
        facts = GraphFacts(self.graph())
        ex = self.EX
        self.assertTrue(facts.applicable(ex + "Pump", ex + "Voltage", "quality"))          # direct
        self.assertTrue(facts.applicable(ex + "Pump", ex + "Pressure", "quality"))         # via a narrower declared filler
        self.assertFalse(facts.applicable(ex + "Pump", ex + "Temperature", "quality"))     # named elsewhere, not reachable
        self.assertFalse(facts.applicable(ex + "Pump", ex + "Missing", "quality"))         # named nowhere

    def test_the_naming_lookup_is_asked_once_per_property_and_filler(self) -> None:
        facts = GraphFacts(self.graph())
        calls = []
        original = facts.graph.query
        facts.graph.query = lambda text, *a, **k: (calls.append(text), original(text, *a, **k))[1]
        for _ in range(3):
            facts.applicable(self.EX + "Pump", self.EX + "Missing", "quality")
        naming = [text for text in calls if "?other" in text]
        self.assertEqual(len(naming), 1)


class ParallelDifferentialTests(unittest.TestCase):
    """The pool must change how long the differential takes and nothing it reports."""

    def test_the_workers_are_a_share_of_the_cores_the_machine_has(self) -> None:
        from validation.ro3_shacl_differential import worker_count

        self.assertEqual(worker_count(50, cores=20), 16)
        self.assertEqual(worker_count(50, cores=8), 6)
        self.assertEqual(worker_count(40, cores=64), 40)   # never more than the groups
        self.assertEqual(worker_count(50, cores=1), 1)
        self.assertEqual(worker_count(50, cores=2), 1)
        self.assertEqual(worker_count(3, cores=20), 3)

    def test_the_cores_come_from_the_machine_not_from_a_constant(self) -> None:
        from validation import ro3_shacl_differential as study

        with mock.patch.object(study.os, "sched_getaffinity", create=True, return_value=set(range(12))):
            self.assertEqual(study.available_cores(), 12)
            self.assertEqual(study.worker_count(50), 9)

    def _rows(self, directory: Path) -> list[dict[str, str]]:
        import dataclasses

        controls = planted_controls(self.catalogue)
        for seed in ("S1", "S2"):
            controls[0]["graph"].serialize(directory / f"{seed}-C3.ttl", format="turtle")
        rows = []
        for number, control in enumerate(controls):
            for seed in ("S1", "S2"):
                expected = [dataclasses.asdict(item) for item in sorted(control["expected"], key=lambda t: t.key())]
                if number == 1 and seed == "S2":
                    expected = []          # a deliberate disagreement, so a reduction runs
                rows.append({
                    "seed": seed, "condition": "C3", "case_id": f"{seed}-{control['id']}", "tier": "single_fault",
                    "operator": "op", "document_json": json.dumps(control["document"]),
                    "expected_tuples": json.dumps(expected), "actual_tuples": json.dumps(expected),
                    "sampled_for": "sample",
                })
        return sorted(rows, key=lambda row: (row["seed"], row["condition"], row["case_id"]))

    def setUp(self) -> None:
        from validation.ro3_shacl_differential import CATALOGUE_PATH

        self.catalogue = load_catalogue(CATALOGUE_PATH)

    def test_one_process_and_a_pool_give_the_same_records_in_the_same_order(self) -> None:
        import tempfile

        from validation.ro3_shacl_differential import CATALOGUE_PATH, run_cases

        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            rows = self._rows(directory)
            serial = run_cases(rows, workers=1, catalogue_path=CATALOGUE_PATH, repo_root=None,
                               conditions_root=directory, log=lambda message: None)
            pooled = run_cases(rows, workers=2, catalogue_path=CATALOGUE_PATH, repo_root=None,
                               conditions_root=directory, log=lambda message: None)
        self.assertEqual(len(serial), len(rows))
        self.assertEqual([record["case_id"] for record in serial], [row["case_id"] for row in rows])
        # The excerpt is the first 300 characters of pySHACL's text report, whose results come out in a
        # different order from one process to the next, so it is left out of the comparison.
        without_excerpt = lambda records: [{k: v for k, v in r.items() if k != "result_excerpt"} for r in records]  # noqa: E731
        self.assertEqual(without_excerpt(serial), without_excerpt(pooled))
        reduced = [record for record in serial if record["minimal_reproducer"]]
        self.assertTrue(reduced, "the deliberate disagreement should have been shrunk")


class MetamorphicInstallTests(unittest.TestCase):
    def test_the_condition_graph_is_installed_in_bounded_batches(self) -> None:
        """One request carrying a whole condition graph outlasted the backend's budget."""
        text = (PACKAGE_ROOT / "ro3_metamorphic_relations.py").read_text(encoding="utf-8")
        self.assertIn("load_condition_graph(", text)
        self.assertNotIn(".load_file(", text)
        self.assertIn("ARROWMAPPER_RO3_CONDITION_BATCH_SIZE", text)
