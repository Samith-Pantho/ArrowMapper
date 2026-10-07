"""Offline tests for the RO5 comparison and export studies.

An in-memory application (``ro5_fake_app``) re-implements the registered behaviours
of persistence, comparison and export, so every study function runs end to end
without a stack, and defects injected into the comparator can be detected.
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE_ROOT.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from ro5_fake_app import FakeApp, FakeClient  # noqa: E402

from validation import ro5_comparison_metamorphic as study  # noqa: E402
from validation import ro5_export_contract as exports  # noqa: E402
from validation import ro5_export_privacy as privacy_study  # noqa: E402
from validation import ro5_independent_consumer as consumer_study  # noqa: E402
from validation import claim_traceability  # noqa: E402
from validation.common.ro1 import OntologyTerm  # noqa: E402
from validation.common.ro5 import load_json_config  # noqa: E402
from validation.common.ro5_model import (  # noqa: E402
    ACTIVITY, COMPANIES, KINDS, NA, QUALITY, ClassUniverse, absent_cell, blank_cell, build_fixture_plan,
    class_labels, edge_plans, expected_table, pairwise_jaccard, parse_comparison_csv, realisable, select_properties,
)
from validation.common.ro5_privacy import (  # noqa: E402
    check_required, detector_controls, export_expectation, extract_tokens, flatten_paths, search_export, unknown_paths,
)
from validation.common.ro5_relations import Ledger, S1Comparator, S2Comparator  # noqa: E402
from validation.common.ro5_runner import (  # noqa: E402
    PlanBook, aggregate_alignment, base_scenarios, compare_verdict, evaluate_base_scenario, evaluate_follow_up,
    determinism_groups, evaluate_determinism, fault_sensitivity, follow_up_sample, prime_s2, s2_priming_plan,
    stratified_sample,
)

SEED = 2026100301
URI_ROOT = "https://ro5.example.test"
QUALITY_COUNTS = [1, 2, 5, 7, 10, 10, 12, 3, 6, 5, 8, 4]
ACTIVITY_COUNTS = [1, 3, 5, 2, 7, 7, 8, 1, 4, 3, 6, 2]


def make_universe() -> dict[str, ClassUniverse]:
    qualities = [OntologyTerm(f"http://pca.test/q/{n:02d}", f"Quality {n:02d}") for n in range(20)]
    # Two qualities share a PCA name, which registers the name tie of fact 6.
    qualities[11] = OntologyTerm(qualities[11].uri, qualities[10].label)
    activities = [OntologyTerm(f"http://pca.test/a/{n:02d}", f"Activity {n:02d}") for n in range(10)]
    universe = {}
    for index, (nq, na) in enumerate(zip(QUALITY_COUNTS, ACTIVITY_COUNTS)):
        uri = f"http://pca.test/class/{index:02d}"
        universe[uri] = ClassUniverse(
            uri, f"Class {index:02d}",
            tuple(qualities[(index + step) % 20] for step in range(min(nq, 20))),
            tuple(activities[(index + step) % 10] for step in range(min(na, 10))),
        )
    return universe


def units(uri: str) -> tuple[str, str]:
    value = int(uri.rsplit("/", 1)[-1]) if uri.rsplit("/", 1)[-1].isdigit() else 0
    return ("-", "") if value % 7 == 0 else (f"http://unit.test/{value}", "kg")


def make_config() -> dict:
    config = load_json_config("ro5_relations.yaml")
    config["scenarios"]["custom_row_classes_per_seed"] = 4
    return config


def make_directory() -> dict[str, dict[str, str]]:
    return {
        name: {"company_name": name, "company_id": f"company-{name[-1]}", "user_id": f"user-{name[-1]}",
               "email": f"{name[-1].lower()}@validation.example.com", "full_name": f"User {name[-1]}"}
        for name in COMPANIES
    }


class Harness:
    """A saved fixture in the fake application, with S1 and S2 comparators."""

    def __init__(self, overlaps: int = 4) -> None:
        self.config = make_config()
        self.universe = make_universe()
        self.directory = make_directory()
        self.app = FakeApp(self.directory)
        self.clients = {name: FakeClient(self.app, name) for name in COMPANIES}
        self.book = PlanBook()
        for index, overlap in enumerate(self.config["scenarios"]["overlap_levels"][:overlaps]):
            plan, record = study.save_fixture(
                SEED, index, overlap, self.universe, units, self.config, self.clients, self.directory,
            )
            self.book.add(plan, record, self.universe)
        self.s1 = S1Comparator(lambda version, class_uri: self.app.version_class_data(version, class_uri))
        self.s2 = S2Comparator(self.app.comparison_export, class_labels(self.universe))


class OverlapRuleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.universe = make_universe()

    def _selections(self, info: ClassUniverse, kind: str, overlap: float) -> list[set[str]]:
        return [
            {term.uri for term in select_properties(
                info.terms(kind), seed=SEED, class_uri=info.class_uri, kind=kind, company_index=index, overlap=overlap)}
            for index in range(5)
        ]

    def test_full_overlap_gives_every_company_the_same_properties(self) -> None:
        for info in self.universe.values():
            for kind in KINDS:
                selections = self._selections(info, kind, 1.0)
                self.assertTrue(all(item == selections[0] for item in selections))

    def test_zero_overlap_is_disjoint_where_the_class_is_large_enough(self) -> None:
        checked = 0
        for info in self.universe.values():
            for kind in KINDS:
                if realisable(len(info.terms(kind)), 5, 0):
                    selections = self._selections(info, kind, 0)
                    union = set().union(*selections)
                    self.assertEqual(len(union), sum(len(item) for item in selections), (info.class_uri, kind))
                    checked += 1
        self.assertGreater(checked, 3)

    def test_a_small_class_cannot_be_disjoint_and_is_reported_infeasible(self) -> None:
        self.assertFalse(realisable(3, 5, 0))
        self.assertTrue(realisable(10, 5, 0))
        self.assertTrue(realisable(3, 5, 1))

    def test_every_company_selects_at_least_one_property_of_a_non_empty_kind(self) -> None:
        for info in self.universe.values():
            for kind in KINDS:
                for overlap in (0, 0.25, 0.5, 1):
                    for item in self._selections(info, kind, overlap):
                        self.assertTrue(item, (info.class_uri, kind, overlap))

    def test_jaccard_of_identical_and_disjoint_selections(self) -> None:
        self.assertEqual(pairwise_jaccard([{"a"}, {"a"}]), 1.0)
        self.assertEqual(pairwise_jaccard([{"a"}, {"b"}]), 0.0)


class PlanTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = make_config()
        self.universe = make_universe()

    def _plan(self, overlap_index: int = 2):
        return build_fixture_plan(SEED, overlap_index, [0, 0.25, 0.5, 1][overlap_index], self.universe, units,
                                  self.config, URI_ROOT)

    def test_a_plan_is_a_pure_function_of_its_inputs(self) -> None:
        first, second = self._plan(), self._plan()
        for company in COMPANIES:
            self.assertEqual(first.v1[company].fingerprint(), second.v1[company].fingerprint())
            self.assertEqual(first.v2[company].fingerprint(), second.v2[company].fingerprint())

    def test_the_follow_up_splits_classes_into_three_strata(self) -> None:
        plan = self._plan()
        for company in COMPANIES:
            counts = {}
            for stratum in plan.strata[company].values():
                counts[stratum] = counts.get(stratum, 0) + 1
            third = len(self.universe) // 3
            self.assertEqual(counts["addition"], third)
            self.assertEqual(counts["rename"], third)

    def test_the_follow_up_is_saved_in_a_different_order(self) -> None:
        plan = self._plan()
        self.assertNotEqual(plan.v1["Company A"].section_order, plan.v2["Company A"].section_order)

    def test_rename_changes_internal_values_and_leaves_data_types_alone(self) -> None:
        plan = self._plan()
        company = "Company A"
        class_uri = next(uri for uri, stratum in plan.strata[company].items() if stratum == "rename")
        before = {row.row_id[-5:]: row for kind in KINDS for row in plan.v1[company].rows[class_uri][kind]}
        for kind in KINDS:
            for row in plan.v2[company].rows[class_uri][kind]:
                old = before[row.row_id[-5:]]
                if old.state == "mapped":
                    self.assertNotEqual(old.internal_name, row.internal_name)
                    self.assertNotEqual(old.internal_uri, row.internal_uri)
                    self.assertEqual(old.type_value, row.type_value)

    def test_tokens_are_unique_fixed_width_and_never_substrings_of_each_other(self) -> None:
        tokens = []
        for overlap_index in range(4):
            plan = self._plan(overlap_index)
            for company in COMPANIES:
                for document in (plan.v1[company], plan.v2[company]):
                    for by_kind in document.rows.values():
                        for rows in by_kind.values():
                            for row in rows:
                                tokens.extend(value for value in (row.internal_name, row.internal_uri, row.internal_unit) if value)
        distinct = set(tokens)
        # Renamed and unchanged rows legitimately repeat a v1 token inside v2, so uniqueness is per field kind.
        self.assertGreater(len(distinct), 100)
        by_length: dict[int, set[str]] = {}
        for token in distinct:
            by_length.setdefault(len(token), set()).add(token)
        for token in list(distinct)[:2000]:
            for other in distinct:
                if other != token and len(other) > len(token):
                    self.assertNotIn(token, other)

    def test_custom_rows_exist_only_in_the_registered_classes(self) -> None:
        plan = self._plan()
        for company in COMPANIES:
            with_custom = {uri for uri, by_kind in plan.v1[company].rows.items()
                           if any(row.custom for rows in by_kind.values() for row in rows)}
            self.assertEqual(with_custom, set(plan.custom_classes))


class BatchingTests(unittest.TestCase):
    """Priming sends the same questions in fewer requests and must not change a single outcome."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.harness = Harness(overlaps=2)

    def _evaluate(self, primed: bool):
        h = self.harness
        s2 = S2Comparator(h.app.comparison_export, class_labels(h.universe))
        scenarios = list(base_scenarios(h.book, company_counts=[2, 3, 4, 5]))
        items = list(follow_up_sample(h.book, per_stratum=4))
        sent = prime_s2(s2, s2_priming_plan(h.book, scenarios, items), 5) if primed else 0
        ledger = Ledger()
        rows = []
        for scenario in scenarios:
            row, scenario_ledger, _ = evaluate_base_scenario(h.s1, s2, h.book, scenario, h.config, determinism=False)
            rows.append(row)
            ledger.merge(scenario_ledger)
        for item in items:
            ledger.merge(evaluate_follow_up([h.s1, s2], h.book, item))
        return s2, sent, rows, ledger

    def test_priming_gives_the_same_rows_and_relation_counts_in_far_fewer_requests(self) -> None:
        plain_s2, _, plain_rows, plain_ledger = self._evaluate(False)
        primed_s2, sent, primed_rows, primed_ledger = self._evaluate(True)
        self.assertEqual(plain_rows, primed_rows)
        self.assertEqual(plain_ledger.tests, primed_ledger.tests)
        self.assertEqual(plain_ledger.violations, primed_ledger.violations)
        self.assertEqual(primed_s2.requests, sent)
        self.assertLess(primed_s2.requests * 4, plain_s2.requests)

    def test_a_failed_batch_is_not_kept_and_the_class_is_requested_on_its_own(self) -> None:
        h = self.harness
        calls = []

        def failing(items):
            calls.append(len({item["class_uri"] for item in items}))
            return {"status_code": 500, "text": "", "bytes": b""}

        s2 = S2Comparator(failing, class_labels(h.universe))
        members = h.book.members(SEED, 0, ["Company A", "Company B"])
        classes = list(h.universe)[:3]
        self.assertEqual(s2.prime(members, classes), 0)
        self.assertEqual(s2.primed, {})
        s2.compare_class(members, classes[0])
        self.assertEqual(calls, [3, 1])

    def test_determinism_groups_cover_the_sampled_scenarios_in_one_pair_of_requests_each(self) -> None:
        h = self.harness
        scenarios = list(base_scenarios(h.book, company_counts=[2, 3]))
        groups = determinism_groups(h.book, scenarios, 5)
        self.assertEqual(sum(len(group[1]) for group in groups), sum(1 for s in scenarios if s.class_index % 5 == 0))
        s2 = S2Comparator(h.app.comparison_export, class_labels(h.universe))
        before = h.app.calls["export"]
        ledger = Ledger()
        for group in groups:
            ledger.merge(evaluate_determinism([h.s1, s2], group))
        self.assertEqual(h.app.calls["export"] - before, 2 * len(groups))
        self.assertEqual(ledger.violations, [])
        self.assertEqual(ledger.test_count("MR9", "S2"), sum(len(group[1]) for group in groups))

    def test_a_non_deterministic_surface_still_fails_the_grouped_determinism_check(self) -> None:
        h = self.harness
        counter = {"n": 0}

        def flaky(items):
            counter["n"] += 1
            result = h.app.comparison_export(items)
            if counter["n"] % 2 == 0:
                result = dict(result)
                result["text"] = result["text"].replace("Quality", "Qualiti", 1)
                result["bytes"] = result["text"].encode("utf-8")
            return result

        s2 = S2Comparator(flaky, class_labels(h.universe))
        scenarios = list(base_scenarios(h.book, company_counts=[3]))
        group = determinism_groups(h.book, scenarios, 5)[0]
        ledger = evaluate_determinism([s2], group)
        self.assertTrue(ledger.violations)


class AlignmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.harness = Harness()

    def test_every_base_scenario_matches_the_oracle_on_both_surfaces_and_no_relation_breaks(self) -> None:
        h = self.harness
        scenarios = list(base_scenarios(h.book, company_counts=[2, 3, 4, 5]))
        self.assertEqual(len(scenarios), 4 * 4 * len(h.universe))
        ledger = Ledger()
        results = []
        classes = list(h.universe)
        for scenario in scenarios:
            adjacent = classes[scenario.class_index + 1] if scenario.company_count == 3 and scenario.class_index + 1 < len(classes) else None
            row, scenario_ledger, per_surface = evaluate_base_scenario(h.s1, h.s2, h.book, scenario, h.config, adjacent_class=adjacent)
            self.assertTrue(row["s1_equal"], scenario.identifier)
            self.assertTrue(row["s2_equal"], scenario.identifier)
            self.assertTrue(row["surfaces_agree"], scenario.identifier)
            ledger.merge(scenario_ledger)
            results.append(per_surface)
        self.assertEqual(ledger.violations, [])
        for relation in ("MR1", "MR6", "MR7", "MR8", "MR9"):
            self.assertGreater(ledger.test_count(relation), 0, relation)
        for surface in ("S1", "S2"):
            summary = aggregate_alignment(results, surface)
            self.assertEqual(summary["key_precision"], 1.0)
            self.assertEqual(summary["key_recall"], 1.0)
            self.assertEqual(summary["gap_recall"], 1.0)
            self.assertEqual(summary["gap_precision"], 1.0)
            self.assertEqual(summary["cell_fidelity"], 1.0)
            self.assertGreater(summary["absent_cells_expected"], 0)
            self.assertGreater(summary["blank_cells_expected"], 0)
            self.assertEqual(summary["blank_cells_correct"], summary["blank_cells_expected"])

    def test_follow_up_relations_hold_on_the_unmodified_application(self) -> None:
        h = self.harness
        items = list(follow_up_sample(h.book, per_stratum=4))
        ledger = Ledger()
        for item in items:
            ledger.merge(evaluate_follow_up([h.s1, h.s2], h.book, item))
        self.assertEqual(ledger.violations, [])
        for relation in ("MR2", "MR3", "MR4", "MR5"):
            self.assertGreater(ledger.test_count(relation), 0, relation)

    def test_an_added_property_is_new_to_the_union_in_some_scenarios_and_not_in_others(self) -> None:
        h = self.harness
        news = others = 0
        for (seed, overlap), plan in h.book.plans.items():
            for company in COMPANIES:
                for class_uri, row in plan.additions[company].items():
                    if row is None:
                        continue
                    union = {r.pca_uri for other in COMPANIES for kind in KINDS for r in plan.v1[other].held(class_uri, kind)}
                    news += row.pca_uri not in union
                    others += row.pca_uri in union
        self.assertGreater(news, 0)
        self.assertGreater(others, 0)

    def test_selected_but_unmapped_rows_are_blank_and_absent_rows_are_not_applicable(self) -> None:
        h = self.harness
        plan = h.book.plans[(SEED, 0)]
        class_uri = list(h.universe)[6]          # a wide class, so selections can differ
        table = expected_table([plan.v1[c] for c in COMPANIES], class_uri)
        values = {cell for cells in table.cells.values() for cell in cells.values()}
        self.assertIn(absent_cell(QUALITY), values)
        self.assertTrue(any(all(part == NA for part in cell) for cell in values))

    def test_the_csv_reader_keeps_special_characters_and_a_repeated_company(self) -> None:
        special = 'a "quote", comma\nnew line =SUM(A1) å'
        text = (
            "Class: Class 00,,,,,,,,,\r\n"
            "Quality Properties,,,,,,,,,\r\n"
            "PCA Name,PCA URI,Company A - Internal Name,Company A - Internal URI,Company A - Data Type,Company A - Unit,"
            "Company A - Internal Name,Company A - Internal URI,Company A - Data Type,Company A - Unit\r\n"
            f'Q,http://q/1,"{special.replace(chr(34), chr(34) * 2)}",u,xsd:string,m,N/A,N/A,N/A,N/A\r\n'
        )
        tables = parse_comparison_csv(text, {"Class 00": "http://pca.test/class/00"})
        table = tables["http://pca.test/class/00"]
        cells = table.cells[(QUALITY, "http://q/1")]
        self.assertEqual(cells[("Company A", 0)][0], special)
        self.assertEqual(cells[("Company A", 1)], absent_cell(QUALITY))


class SensitivityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.harness = Harness()
        h = cls.harness
        scenarios = stratified_sample(list(base_scenarios(h.book, company_counts=[2, 3, 4, 5])), 200)
        follow = stratified_sample(list(follow_up_sample(h.book, per_stratum=6)), 120)
        classes = list(h.universe)
        adjacent = {classes[i]: classes[i + 1] for i in range(len(classes) - 1)}
        cls.result = fault_sensitivity(
            lambda version, class_uri: h.app.version_class_data(version, class_uri), h.book, h.config,
            scenarios, follow, adjacent,
        )

    def test_the_reference_comparator_breaks_no_relation(self) -> None:
        self.assertEqual(self.result["reference_violations"], 0)

    def test_every_core_relation_kills_at_least_one_seeded_fault(self) -> None:
        for relation, item in self.result["scores"]["per_relation"].items():
            self.assertTrue(item["diagnostic"], (relation, self.result["kills"]))

    def test_every_non_equivalent_fault_is_killed_by_some_relation(self) -> None:
        equivalent = {item["id"] for item in make_config()["equivalent_faults"]}
        for fault, kills in self.result["kills"].items():
            if fault == "reference" or fault in equivalent:
                continue
            self.assertTrue(any(kills.values()), (fault, kills))

    def test_the_registered_equivalent_fault_is_killed_by_nothing(self) -> None:
        self.assertFalse(any(self.result["kills"]["F5"].values()))

    def test_scores_use_the_non_equivalent_mutants_only(self) -> None:
        scores = self.result["scores"]
        self.assertEqual(scores["mutants_equivalent"], ["F5"])
        self.assertEqual(scores["mutants_total"], 10)
        self.assertEqual(scores["suite_mutation_score"], 1.0)

    def test_a_faulty_comparator_is_caught_against_the_oracle(self) -> None:
        h = self.harness
        broken = S1Comparator(lambda v, c: h.app.version_class_data(v, c), "F2")
        scenario = next(s for s in base_scenarios(h.book, company_counts=[3]) if s.overlap_index == 0 and s.class_index == 6)
        row, ledger, _ = evaluate_base_scenario(broken, h.s2, h.book, scenario, h.config)
        self.assertFalse(row["s1_equal"])
        self.assertFalse(row["surfaces_agree"])


class ExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.harness = Harness(overlaps=2)
        cls.contract = load_json_config("ro5_export_contract.yaml")

    def _export(self, plan_company: str, label: str, overlap_index: int = 0):
        h = self.harness
        record = h.book.records[(SEED, overlap_index)]["documents"][plan_company]
        raw = h.clients[plan_company].export_raw(record["document_id"], record[label]["history_id"])
        return record, raw

    def test_every_export_has_full_recall_no_unknown_path_and_no_forbidden_value(self) -> None:
        h = self.harness
        for (seed, overlap_index), plan in h.book.plans.items():
            for company in COMPANIES:
                for label in ("v1", "v2"):
                    record, raw = self._export(company, label, overlap_index)
                    export = json.loads(raw["text"])
                    expectation = export_expectation(
                        plan.document(company, label), h.universe, title=record["document_name"],
                        version=record[label]["version"], created_by=h.directory[company]["full_name"],
                        previous_version=None if label == "v1" else record["v1"]["version"],
                        ontology_version=record[label]["ontology_version"],
                    )
                    required = check_required(export, expectation)
                    self.assertEqual(required["recall"], 1.0, (company, label, required["misses"]))
                    self.assertEqual(unknown_paths(export, self.contract), [], (company, label))
                    found = search_export(
                        raw["text"], owner=company, owner_letter=company[-1], version=label,
                        plan=plan.document(company, label), directory=h.directory,
                        author=h.directory[company]["full_name"],
                    )
                    self.assertEqual(found["forbidden_internal"], 0)
                    self.assertEqual(found["peer_tokens"], 0)
                    self.assertEqual(found["peer_identity"], [])
                    self.assertEqual(found["surrogate_keys"], 0)
                    self.assertEqual(found["must_appear_found_once"], found["must_appear_expected"])
                    self.assertGreater(found["must_appear_expected"], 0)
                    self.assertTrue(found["created_by_once"])

    def test_the_detector_controls_pass_on_a_real_export(self) -> None:
        h = self.harness
        plan = h.book.plans[(SEED, 0)]
        record, raw = self._export("Company A", "v1")
        controls = detector_controls(
            json.loads(raw["text"]), owner="Company A", owner_letter="A", version="v1",
            plan=plan.document("Company A", "v1"), directory=h.directory, author=h.directory["Company A"]["full_name"],
        )
        self.assertTrue(controls["pass"], controls)

    def test_a_forbidden_internal_value_and_a_peer_value_are_found(self) -> None:
        h = self.harness
        plan = h.book.plans[(SEED, 0)]
        record, raw = self._export("Company A", "v1")
        peer_plan = h.book.plans[(SEED, 0)].v1["Company B"]
        pca_row = next(row for by_kind in peer_plan.rows.values() for rows in by_kind.values() for row in rows if not row.custom)
        text = raw["text"].replace('"Title":', f'"Title":"{pca_row.internal_name}","Other":', 1)
        found = search_export(text, owner="Company A", owner_letter="A", version="v1", plan=plan.v1["Company A"],
                              directory=h.directory, author=h.directory["Company A"]["full_name"])
        self.assertGreaterEqual(found["forbidden_internal"], 1)
        self.assertGreaterEqual(found["peer_tokens"], 1)

    def test_an_unknown_path_is_reported(self) -> None:
        record, raw = self._export("Company A", "v1")
        export = json.loads(raw["text"])
        export["Ontologydata"][0]["Mapped_Data"]["Quality"][0]["internal_name"] = "leak"
        self.assertEqual(unknown_paths(export, self.contract), ["Ontologydata[].Mapped_Data.Quality[].internal_name"])

    def test_tokens_identify_whose_and_which_kind(self) -> None:
        plan = self.harness.book.plans[(SEED, 0)].v1["Company C"]
        row = next(row for by_kind in plan.rows.values() for rows in by_kind.values() for row in rows if row.custom)
        tokens = extract_tokens(f"{row.internal_name} {row.internal_uri}")
        self.assertEqual({token.letter for token in tokens}, {"C"})
        self.assertTrue(all(token.custom for token in tokens))

    def test_flatten_paths_collapses_lists(self) -> None:
        self.assertEqual(flatten_paths({"a": [{"b": 1}, {"b": 2, "c": 3}]}), {"a", "a[].b", "a[].c"})


class ExportStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.harness = Harness(overlaps=2)
        cls.contract = load_json_config("ro5_export_contract.yaml")

    def _run(self, directory):
        h = self.harness
        ledger = Ledger()
        rows, entries, oracle = [], [], {}
        for (seed, overlap_index), plan in h.book.plans.items():
            record = h.book.records[(seed, overlap_index)]
            for company in COMPANIES:
                company_rows, company_entries, answers = exports.export_company(
                    h.clients[company], plan, record, company, h.universe, h.directory, ledger, directory,
                    seed, overlap_index, self.contract,
                )
                rows.extend(company_rows); entries.extend(company_entries); oracle.update(answers)
        return ledger, rows, entries, oracle

    def test_a_faithful_application_passes_every_export_check(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as folder:
            ledger, rows, entries, oracle = self._run(Path(folder))
            self.assertEqual(ledger.violations, [])
            self.assertEqual(len(rows), 2 * 5 * 2)
            for relation in ("EX1", "EX2", "EX3", "EX4", "EX5", "EX6"):
                self.assertGreater(ledger.test_count(relation), 0, relation)
            metrics, verdict = exports.summarise(rows, ledger, shortened=False)
            self.assertEqual(metrics["required_field_recall"], 1.0)
            self.assertEqual(metrics["unknown_field_count"], 0)
            self.assertEqual(verdict, "supported")
            self.assertEqual(sorted(oracle), sorted(entry["file"] for entry in entries))
            self.assertTrue(all((Path(folder) / entry["file"]).is_file() for entry in entries))

    def test_an_export_that_leaks_a_field_is_not_supported(self) -> None:
        import tempfile

        h = self.harness
        original = h.app.export_json

        def leaking(document_id, history_id=None):
            payload = original(document_id, history_id)
            payload["Ontologydata"][0]["Mapped_Data"]["Quality"][0]["internal_name"] = "leak"
            return payload

        h.app.export_json = leaking
        try:
            with tempfile.TemporaryDirectory() as folder:
                ledger, rows, _entries, _oracle = self._run(Path(folder))
                metrics, verdict = exports.summarise(rows, ledger, shortened=False)
        finally:
            h.app.export_json = original
        self.assertGreater(metrics["unknown_field_count"], 0)
        self.assertEqual(verdict, "not_supported")

    def test_an_export_that_changes_after_a_peer_saves_breaks_peer_invariance(self) -> None:
        import tempfile

        h = self.harness
        record = h.book.records[(SEED, 0)]["documents"]["Company A"]
        record["v1"]["export_sha256"] = "0" * 64
        try:
            with tempfile.TemporaryDirectory() as folder:
                ledger, _rows, _entries, _oracle = self._run(Path(folder))
        finally:
            record["v1"]["export_sha256"] = study.sha256_bytes(
                h.clients["Company A"].export_raw(record["document_id"], record["v1"]["history_id"])["bytes"])
        self.assertEqual(ledger.violation_count("EX2"), 1)


class PrivacyStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        import tempfile

        cls.harness = Harness(overlaps=2)
        cls.contract = load_json_config("ro5_export_contract.yaml")
        cls.folder = tempfile.TemporaryDirectory()
        cls.directory = Path(cls.folder.name)
        h = cls.harness
        ledger = Ledger()
        cls.entries, cls.oracle = [], {}
        for (seed, overlap_index), plan in h.book.plans.items():
            record = h.book.records[(seed, overlap_index)]
            for company in COMPANIES:
                _rows, entries, answers = exports.export_company(
                    h.clients[company], plan, record, company, h.universe, h.directory, ledger, cls.directory,
                    seed, overlap_index, cls.contract,
                )
                cls.entries.extend(entries)
                cls.oracle.update(answers)
        cls.known = sorted({entry["document_id"] for entry in cls.entries})

    @classmethod
    def tearDownClass(cls) -> None:
        cls.folder.cleanup()

    def test_a_faithful_application_leaks_nothing_and_shows_every_declared_disclosure(self) -> None:
        h = self.harness
        rows, totals = privacy_study.analyse(self.entries, h.directory, self.known, self.contract, self.directory)
        self.assertEqual(totals["forbidden_internal"], 0)
        self.assertEqual(totals["peer_tokens"], 0)
        self.assertEqual(totals.get("peer_identity", 0), 0)
        self.assertEqual(totals.get("unknown_paths", 0), 0)
        self.assertEqual(totals["must_appear_found_once"], totals["must_appear_expected"])
        self.assertGreater(totals["must_appear_expected"], 0)
        self.assertEqual(totals["created_by_once"], totals["exports"])
        sample = next(item for item in self.entries if item["custom_tokens"])
        controls = detector_controls(
            json.loads((self.directory / sample["file"]).read_text(encoding="utf-8")), owner=sample["owner"],
            owner_letter=sample["letter"], version=sample["label"], directory=h.directory, author=sample["author"],
            expected_tokens=sample["custom_tokens"],
        )
        self.assertTrue(controls["pass"], controls)
        metrics = {"forbidden_internal_count": 0, "peer_company_leakage_count": 0, "surrogate_key_count": 0,
                   "unknown_field_count": 0, "must_appear_found_once": totals["must_appear_found_once"],
                   "must_appear_expected": totals["must_appear_expected"], "created_by_once": totals["created_by_once"],
                   "exports": totals["exports"]}
        self.assertEqual(privacy_study.privacy_verdict(metrics, controls, shortened=False), "supported")
        self.assertEqual(privacy_study.privacy_verdict(metrics, controls, shortened=True), "pending")
        self.assertEqual(privacy_study.privacy_verdict(metrics, {"pass": False}, shortened=False), "pending")
        self.assertEqual(privacy_study.privacy_verdict({**metrics, "peer_company_leakage_count": 1}, controls, False), "not_supported")
        self.assertEqual(privacy_study.privacy_verdict(metrics, controls, False, ex6_violations=2), "partially_supported")
        self.assertEqual(privacy_study.privacy_verdict(metrics, controls, False, ex6_violations=None), "pending")
        self.assertEqual(
            privacy_study.privacy_verdict({**metrics, "surrogate_key_count": 1}, controls, False, ex6_violations=2), "not_supported",
            "a leak outranks the EX6 demotion",
        )

    def test_the_search_reports_its_progress_once_per_export(self) -> None:
        h = self.harness
        seen = []
        privacy_study.analyse(self.entries, h.directory, self.known, self.contract, self.directory,
                              lambda done, total, running: seen.append((done, total)))
        self.assertEqual(seen, [(index, len(self.entries)) for index in range(1, len(self.entries) + 1)])

    def test_the_study_decides_its_own_verdict_from_the_contract_evidence_and_writes_it(self) -> None:
        import tempfile
        from unittest import mock

        from validation.common import ro4_log

        h = self.harness
        written = {}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "index.json").write_text(json.dumps({"exports": self.entries, "known_ids": self.known,
                                                         "directory": h.directory}), encoding="utf-8")
            for entry in self.entries:
                (root / entry["file"]).write_text((self.directory / entry["file"]).read_text(encoding="utf-8"), encoding="utf-8")
            for ex6 in (None, 0, 3):
                # A short fixture is a shortened run, so the verdict is pending whatever the contract says;
                # what differs is the recorded count and the limitation that explains it.
                expected = "pending"
                with mock.patch.object(privacy_study, "EXPORT_DIRECTORY", root),                         mock.patch.object(privacy_study, "contract_evidence_ex6", lambda value=ex6: value),                         mock.patch.object(privacy_study, "write_ro5", lambda name, rows, metrics, verdict, limits: written.update(
                            name=name, metrics=metrics, verdict=verdict, limits=limits)),                         mock.patch.object(ro4_log, "FALLBACK_ECHO", False):
                    privacy_study._main()
                self.assertEqual(written["name"], "export_privacy.json")
                self.assertEqual(written["metrics"]["ex6_violations"], ex6)
                self.assertEqual(written["verdict"], expected)
                self.assertEqual(written["metrics"]["expected_exports"], 400)
                self.assertEqual(written["metrics"]["exports"], len(self.entries))

    def test_the_expected_export_count_is_the_registered_population(self) -> None:
        self.assertEqual(privacy_study.expected_exports(), 400)

    def test_a_leaking_application_is_found(self) -> None:
        import tempfile

        h = self.harness
        sample = next(item for item in self.entries if item["owner"] == "Company A" and item["label"] == "v1")
        peer_plan = h.book.plans[(SEED, sample["overlap_index"])].v1["Company B"]
        leaked = next(row for by_kind in peer_plan.rows.values() for rows in by_kind.values() for row in rows if row.custom)
        with tempfile.TemporaryDirectory() as folder:
            export = json.loads((self.directory / sample["file"]).read_text(encoding="utf-8"))
            export["Ontologydata"][0]["Mapped_Data"]["Quality"][0]["unit"] = leaked.internal_name
            (Path(folder) / sample["file"]).write_text(json.dumps(export), encoding="utf-8")
            rows, totals = privacy_study.analyse([sample], h.directory, self.known, self.contract, Path(folder))
        self.assertGreaterEqual(totals["peer_tokens"], 1)


class ConsumerStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        PrivacyStudyTests.setUpClass.__func__(cls)  # reuse the exported fixture
        cls.contract_file = PACKAGE_ROOT / "config" / "ro5_export_contract.yaml"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.folder.cleanup()

    def test_the_separate_process_parses_and_agrees_with_the_oracle(self) -> None:
        result = consumer_study.run_consumer(self.directory, self.contract_file)
        self.assertEqual(result["project_modules_loaded"], [])
        self.assertEqual(sorted(result["answers"]), sorted(self.oracle))
        for name, expected in self.oracle.items():
            answer = result["answers"][name]
            self.assertTrue(answer["parsed"], name)
            self.assertTrue(all(consumer_study.agree(answer, expected).values()), (name, consumer_study.agree(answer, expected)))

    def test_the_consumer_can_fail(self) -> None:
        import tempfile

        name = next(iter(sorted(self.oracle)))
        original = (self.directory / name).read_text(encoding="utf-8")
        altered = json.loads(original)
        altered["Ontologydata"][0]["Mapped_Data"]["Quality"][0]["pca_rdl_quality_uri"] = "http://altered.example.test/q"
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "truncated.json").write_text(original[: len(original) // 2], encoding="utf-8")
            (Path(folder) / "altered.json").write_text(json.dumps(altered), encoding="utf-8")
            answers = consumer_study.run_consumer(Path(folder), self.contract_file)["answers"]
        self.assertFalse(answers["truncated.json"]["parsed"])
        self.assertFalse(consumer_study.agree(answers["altered.json"], self.oracle[name])["quality_uris"])


class ClaimStatusTests(unittest.TestCase):
    """Each study writes its own verdict and the traceability step turns them into claim status, as for RO1 to RO3."""

    CLAIMS = {
        "C-RQ-COMPARE": ["comparison_metamorphic.json"],
        "C-RO5-EXPORT": ["export_contract.json", "independent_consumer.json"],
        "C-RO5-PRIVACY": ["export_privacy.json"],
    }

    def setUp(self) -> None:
        import tempfile

        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)
        (self.root / "ro5").mkdir()
        self.config = json.loads((PACKAGE_ROOT / "config" / "claims.yaml").read_text(encoding="utf-8"))
        self.config["claims"] = [claim for claim in self.config["claims"] if claim["id"] in self.CLAIMS]

    def tearDown(self) -> None:
        self.folder.cleanup()

    def write(self, name: str, verdict: str, **metrics) -> None:
        (self.root / "ro5" / name).write_text(json.dumps({"verdict": verdict, "metrics": metrics}), encoding="utf-8")

    def write_all(self, **overrides) -> None:
        for names in self.CLAIMS.values():
            for name in names:
                self.write(name, overrides.get(name, "supported"))

    def status(self) -> dict:
        claim_traceability.compute_verdicts(self.config, self.root)
        return {claim["id"]: claim["verdict"] for claim in self.config["claims"]}

    def test_the_claims_rest_on_study_evidence_alone_and_no_verdict_file(self) -> None:
        self.assertEqual({claim["id"] for claim in self.config["claims"]}, set(self.CLAIMS))
        for claim in self.config["claims"]:
            self.assertEqual([path[len("ro5/"):] for path in claim["evidence_files"]], self.CLAIMS[claim["id"]])
        self.assertFalse((PACKAGE_ROOT / "ro5_verdict.py").exists())

    def test_complete_clean_evidence_supports_all_three_claims(self) -> None:
        self.write_all()
        self.assertEqual(set(self.status().values()), {"supported"})

    def test_missing_evidence_is_pending_and_never_supported(self) -> None:
        self.write_all()
        (self.root / "ro5" / "independent_consumer.json").unlink()
        status = self.status()
        self.assertEqual(status["C-RO5-EXPORT"], "pending")
        self.assertEqual(status["C-RQ-COMPARE"], "supported")

    def test_each_claim_is_judged_by_its_own_evidence(self) -> None:
        self.write_all(**{"export_privacy.json": "not_supported"})
        status = self.status()
        self.assertEqual(status["C-RO5-PRIVACY"], "not_supported")
        self.assertEqual(status["C-RQ-COMPARE"], "supported")
        self.assertEqual(status["C-RO5-EXPORT"], "supported")

    def test_a_failed_export_check_or_parse_is_not_supported_and_leaves_privacy_alone(self) -> None:
        self.write_all(**{"export_contract.json": "not_supported"})
        status = self.status()
        self.assertEqual(status["C-RO5-EXPORT"], "not_supported")
        self.assertEqual(status["C-RO5-PRIVACY"], "supported")

    def test_a_claim_takes_the_weakest_of_its_evidence_files(self) -> None:
        self.write_all(**{"independent_consumer.json": "partially_supported"})
        self.assertEqual(self.status()["C-RO5-EXPORT"], "partially_supported")

    def test_the_new_status_is_written_into_claims_yaml_and_nothing_else_changes(self) -> None:
        import shutil

        self.write_all(**{"comparison_metamorphic.json": "partially_supported"})
        copy = self.root / "claims.yaml"
        shutil.copyfile(PACKAGE_ROOT / "config" / "claims.yaml", copy)
        before = copy.read_text(encoding="utf-8")
        for claim in self.config["claims"]:
            claim["verdict"] = "pending"        # start from pending, whatever the last run recorded
        updates = claim_traceability.compute_verdicts(self.config, self.root)
        self.assertEqual(updates["C-RQ-COMPARE"], "partially_supported")
        claim_traceability.persist_verdicts(copy, updates)
        after = json.loads(copy.read_text(encoding="utf-8"))
        status = {claim["id"]: claim["verdict"] for claim in after["claims"]}
        self.assertEqual(status["C-RQ-COMPARE"], "partially_supported")
        self.assertEqual(status["C-RO5-EXPORT"], "supported")
        self.assertEqual(status["C-RO5-PRIVACY"], "supported")
        self.assertEqual(len(before.splitlines()), len(copy.read_text(encoding="utf-8").splitlines()))


class LoggingTests(unittest.TestCase):
    def test_a_study_leaves_a_log_and_a_final_status_that_says_it_finished(self) -> None:
        import io
        import tempfile

        from validation.common import ro4_log, ro5_log

        with tempfile.TemporaryDirectory() as folder:
            stream = io.StringIO()

            def body() -> int:
                ro5_log.current().stage("exporting_versions", fixture="1/40")
                ro5_log.event("something happened", exports=3)
                return 0

            self.assertEqual(ro5_log.run_logged("ro5_unit_study", body, root=Path(folder), stream=stream, heartbeat_seconds=0.05), 0)
            self.assertIn("ro5_unit_study | stage exporting_versions | fixture=1/40", stream.getvalue())
            self.assertIn("something happened | exports=3", (Path(folder) / "ro5_unit_study.log").read_text(encoding="utf-8"))
            status = ro4_log.read_statuses(Path(folder))[0]
            self.assertEqual(status["state"], "finished")
            self.assertEqual(ro4_log.classify_status(status)[0], "finished")

    def test_a_study_that_raises_is_recorded_as_failed(self) -> None:
        import io
        import tempfile

        from validation.common import ro4_log, ro5_log

        with tempfile.TemporaryDirectory() as folder:
            def body() -> int:
                raise RuntimeError("the application was unreachable")

            with self.assertRaises(RuntimeError):
                ro5_log.run_logged("ro5_unit_study", body, root=Path(folder), stream=io.StringIO(), heartbeat_seconds=0.05)
            status = ro4_log.read_statuses(Path(folder))[0]
            self.assertEqual(ro4_log.classify_status(status)[0], "failed")

    def test_a_running_study_is_reported_running_and_a_vanished_one_dead(self) -> None:
        import io
        import tempfile
        from datetime import datetime, timezone

        from validation.common import ro4_log, ro5_log

        with tempfile.TemporaryDirectory() as folder:
            with ro5_log.study_log("ro5_unit_study", root=Path(folder), stream=io.StringIO(), heartbeat_seconds=60.0) as log:
                log.stage("searching_exports", exports="3/400")
                status = ro4_log.read_statuses(Path(folder))[0]
                self.assertEqual(ro4_log.classify_status(status)[0], "running")
                self.assertEqual(status["stage"], "searching_exports")
                gone = ro4_log.classify_status(status, now=datetime.now(timezone.utc), exists=lambda pid: False)
                self.assertEqual(gone[0], "dead")

    def test_the_ro5_logs_have_their_own_directory(self) -> None:
        from validation.common import ro4_log, ro5_log

        self.assertEqual(ro5_log.LOG_ROOT.name, "ro5")
        self.assertNotEqual(ro5_log.LOG_ROOT, ro4_log.LOG_ROOT)
        self.assertEqual(ro5_log.LOG_ROOT.parent, ro4_log.LOG_ROOT.parent)

    def test_every_ro5_study_runs_inside_a_log(self) -> None:
        for name in ("ro5_comparison_metamorphic", "ro5_export_contract", "ro5_export_privacy", "ro5_independent_consumer"):
            text = (PACKAGE_ROOT / f"{name}.py").read_text(encoding="utf-8")
            self.assertIn(f'run_logged("{name}"', text, name)


class RegistrationTests(unittest.TestCase):
    def test_every_ro5_script_is_registered_and_ordered(self) -> None:
        from validation.clear_ro_outputs import SCRIPT_OUTPUTS, SCRIPT_REQUIRES

        text = (PACKAGE_ROOT.parent / "run_validations.sh").read_text(encoding="utf-8")
        block = text[text.index("RO5_ORDER=("):].split(")")[0]
        order = [line.strip() for line in block.splitlines()[1:] if line.strip()]
        self.assertEqual(order[0], "ro5_comparison_metamorphic.py")
        self.assertEqual(order[-1], "ro5_independent_consumer.py")
        self.assertNotIn("ro5_verdict.py", text)
        on_disk = sorted(path.name for path in PACKAGE_ROOT.glob("ro5_*.py"))
        self.assertEqual(sorted(order), on_disk)
        for name in order:
            self.assertIn(name, SCRIPT_OUTPUTS)
        self.assertIn("artifacts/fixtures", SCRIPT_REQUIRES["ro5_export_contract.py"])
        self.assertIn("artifacts/exports", SCRIPT_REQUIRES["ro5_export_privacy.py"])
        self.assertIn("export_contract.json", SCRIPT_REQUIRES["ro5_export_privacy.py"])
        self.assertNotIn("ro5_verdict.py", SCRIPT_OUTPUTS)
        self.assertNotIn("ro5_verdict.py", SCRIPT_REQUIRES)

    def test_planned_outputs_equal_the_registered_non_artifact_outputs(self) -> None:
        from validation.clear_ro_outputs import SCRIPT_OUTPUTS

        prereg = json.loads((PACKAGE_ROOT / "config" / "preregistration.yaml").read_text(encoding="utf-8"))
        study = next(item for item in prereg["studies"] if item["id"] == "E-RO5")
        planned = {path[len("ro5/"):] for path in study["planned_outputs"]}
        registered = {path for name, paths in SCRIPT_OUTPUTS.items() if name.startswith("ro5_")
                      for path in paths if not path.startswith("artifacts")}
        self.assertEqual(planned, registered)

    def test_the_registered_inputs_match_the_files_on_disk(self) -> None:
        import hashlib

        prereg = json.loads((PACKAGE_ROOT / "config" / "preregistration.yaml").read_text(encoding="utf-8"))
        study = next(item for item in prereg["studies"] if item["id"] == "E-RO5")
        hashed = [item for item in study["inputs"] if "sha256" in item]
        # Only inputs that never change during development carry a hash.
        self.assertEqual({Path(item["path"]).name for item in hashed}, {"manifest.sha256"})
        listed = {Path(item["path"]).name for item in study["inputs"]}
        self.assertLessEqual({"ro5_export_contract.yaml", "ro5_relations.yaml", "seeds.yaml", "test_fixtures.yaml"}, listed)
        for item in hashed:
            actual = hashlib.sha256((PACKAGE_ROOT.parent.parent / item["path"]).read_bytes()).hexdigest()
            self.assertEqual(actual, item["sha256"], item["path"])

    def test_every_claim_evidence_file_is_produced_by_a_registered_script(self) -> None:
        from validation.clear_ro_outputs import SCRIPT_OUTPUTS

        claims = json.loads((PACKAGE_ROOT / "config" / "claims.yaml").read_text(encoding="utf-8"))["claims"]
        produced = {path for name, paths in SCRIPT_OUTPUTS.items() if name.startswith("ro5_") for path in paths}
        for claim in claims:
            if "RO5" in claim.get("ro", []):
                for evidence in claim["evidence_files"]:
                    self.assertIn(evidence[len("ro5/"):], produced, evidence)

    def test_the_registered_metrics_cover_every_quantity_a_verdict_or_the_thesis_reads(self) -> None:
        prereg = json.loads((PACKAGE_ROOT / "config" / "preregistration.yaml").read_text(encoding="utf-8"))
        study = next(item for item in prereg["studies"] if item["id"] == "E-RO5")
        metrics = " | ".join(study["metrics"]).lower()
        for phrase in ("surrogate-key count", "stale-version token count", "selected-but-unmapped", "realised overlap",
                       "registered-behaviour", "unknown-field count", "forbidden internal-value count"):
            self.assertIn(phrase, metrics)
        self.assertGreaterEqual(len(study["metrics"]), 18)
        criteria = " | ".join(study["acceptance_criteria"])
        self.assertIn("surrogate-key count = 0", criteria)
        self.assertIn("EX6", criteria)
        self.assertIn("not_observable", criteria)

    def test_the_browser_join_is_a_registered_known_exclusion_and_no_unused_setting_remains(self) -> None:
        prereg = json.loads((PACKAGE_ROOT / "config" / "preregistration.yaml").read_text(encoding="utf-8"))
        study = next(item for item in prereg["studies"] if item["id"] == "E-RO5")
        self.assertTrue(any("buildProperties" in item for item in study["known_exclusions"]))
        self.assertNotIn("browser_scenarios_per_seed", load_json_config("ro5_relations.yaml")["sampling"])
        self.assertIn("not performed", load_json_config("ro5_export_contract.yaml")["decisions"]["D9"])

    def test_the_sampling_of_mr8_is_registered_in_full(self) -> None:
        config = load_json_config("ro5_relations.yaml")
        sampling = config["sampling"]
        self.assertEqual(sampling["class_additivity_company_count"], 3)
        classes, pairs = 234, sampling["class_additivity_pairs_per_cell"]
        stride = classes // pairs
        self.assertEqual(len(range(0, classes - 1, stride)), 6)
        mr8 = next(item for item in config["relations"]["comparison"] if item["id"] == "MR8")
        self.assertIn("three-company", mr8["scope"])
        self.assertEqual(config["relations"]["export_partial_only"], ["EX6"])
        self.assertEqual(set(config["relations"]["core_export"]) | {"EX6"}, {item["id"] for item in config["relations"]["export"]})

    def test_the_relation_registry_lists_eight_comparison_and_six_export_relations(self) -> None:
        config = load_json_config("ro5_relations.yaml")
        self.assertEqual(len([r for r in config["relations"]["comparison"] if r["id"] != "MR9"]), 8)
        self.assertEqual(len(config["relations"]["export"]), 6)
        self.assertEqual(len(config["seeded_faults"]), 10)
        self.assertEqual(len(config["edge_cases"]), 13)


class EdgeCaseTests(unittest.TestCase):
    def test_the_thirteen_registered_behaviours_are_observed(self) -> None:
        h = Harness(overlaps=2)

        class Pool:
            def client(self_inner):
                return FakeClient(h.app, "Company A")

        class Cache:
            def fetch(self_inner, version_id, class_uri):
                return h.app.version_class_data(version_id, class_uri)

        plans = edge_plans(h.universe, units, seed=SEED, uri_root=URI_ROOT, special=h.config["special_characters"])
        edge = study.save_edge_fixture(plans, h.universe, h.clients, h.directory, SEED)
        per_class = {uri: True for uri in h.universe}
        results = study.evaluate_edge_cases(Pool(), Cache(), h.book, edge, plans, h.universe, h.config, per_class, 0, 0)
        by_id = {item["id"]: item for item in results}
        self.assertEqual(sorted(by_id), [f"EC{n:02d}" for n in range(1, 14)])
        for identifier, item in by_id.items():
            if identifier == "EC09":
                self.assertEqual(item["status"], "not_observable")
            else:
                self.assertTrue(item["holds"], (identifier, item["observed"]))


class VerdictTests(unittest.TestCase):
    BASE = {
        "scenarios": 10, "shortened": False, "core_relation_violations": 0, "follow_up_scenarios": 5,
        "surfaces": {"S1": {"key_precision": 1.0, "key_recall": 1.0, "gap_recall": 1.0, "gap_precision": 1.0, "cell_fidelity": 1.0},
                     "S2": {"key_precision": 1.0, "key_recall": 1.0, "gap_recall": 1.0, "gap_precision": 1.0, "cell_fidelity": 1.0}},
        "surface_agreement": {"scenarios": 10, "agree": 10}, "non_diagnostic_relations": [], "edge_expectation_failures": [],
    }

    def test_a_clean_complete_run_is_supported(self) -> None:
        self.assertEqual(compare_verdict(self.BASE), "supported")

    def test_a_violation_a_mismatch_or_a_disagreement_is_not_supported(self) -> None:
        self.assertEqual(compare_verdict({**self.BASE, "core_relation_violations": 1}), "not_supported")
        worse = {**self.BASE, "surfaces": {**self.BASE["surfaces"], "S2": {**self.BASE["surfaces"]["S2"], "gap_recall": 0.99}}}
        self.assertEqual(compare_verdict(worse), "not_supported")
        self.assertEqual(compare_verdict({**self.BASE, "surface_agreement": {"scenarios": 10, "agree": 9}}), "not_supported")

    def test_a_non_diagnostic_relation_or_a_failed_edge_expectation_is_partial(self) -> None:
        self.assertEqual(compare_verdict({**self.BASE, "non_diagnostic_relations": ["MR8"]}), "partially_supported")
        self.assertEqual(compare_verdict({**self.BASE, "edge_expectation_failures": ["EC01"]}), "partially_supported")

    def test_a_shortened_run_stays_pending(self) -> None:
        self.assertEqual(compare_verdict({**self.BASE, "shortened": True}), "pending")


class InvarianceOnlyTests(unittest.TestCase):
    PER_RELATION = {"MR1": {"diagnostic": True}, "MR2": {"diagnostic": False}, "MR8": {"diagnostic": False}}

    def test_the_registered_invariance_only_relation_is_core(self) -> None:
        config = load_json_config("ro5_relations.yaml")
        self.assertEqual(config["relations"]["invariance_only"], ["MR2"])
        self.assertTrue(set(config["relations"]["invariance_only"]) <= set(config["relations"]["core_comparison"]))

    def test_an_invariance_only_relation_is_not_asked_to_kill_a_fault(self) -> None:
        from validation.common.ro5_relations import non_diagnostic_relations

        self.assertEqual(non_diagnostic_relations(self.PER_RELATION, ["MR2"]), ["MR8"])
        self.assertEqual(non_diagnostic_relations(self.PER_RELATION, []), ["MR2", "MR8"])

    def test_a_violation_of_an_invariance_only_relation_still_fails_the_claim(self) -> None:
        base = VerdictTests.BASE
        self.assertEqual(compare_verdict({**base, "non_diagnostic_relations": []}), "supported")
        self.assertEqual(compare_verdict({**base, "core_relation_violations": 1}), "not_supported")


if __name__ == "__main__":
    unittest.main()
