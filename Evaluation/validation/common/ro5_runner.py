"""Scenario evaluation for the RO5 comparison study, separated from the live wiring.

Everything here takes comparators and plans as arguments, so the same code runs
against the deployed application (through the S1 and S2 adapters) and against an
in-memory stand-in in the unit tests.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Iterator, Mapping, Sequence

from validation.common.ro5_model import (
    COMPANIES, KINDS, QUALITY, ClassUniverse, DocumentPlan, FixturePlan, Member, RowKey, absent_cell,
    class_labels, compare_tables, expected_table, pairwise_jaccard, realisable, select_properties,
    selection_size, core_size,
)
from validation.common.ro5_relations import (
    Comparator, Ledger, S1Comparator, check_follow_up, check_identity, check_mr1, check_mr6, check_mr7,
    check_mr8, check_mr9, check_mr9_group, member_key,
)

SURFACE_S1, SURFACE_S2 = "S1", "S2"


@dataclass
class PlanBook:
    """The fixture plans and the saved identifiers of every (seed, overlap) fixture."""

    plans: dict[tuple[int, int], FixturePlan] = field(default_factory=dict)
    records: dict[tuple[int, int], dict[str, Any]] = field(default_factory=dict)
    universes: dict[int, dict[str, ClassUniverse]] = field(default_factory=dict)

    def add(self, plan: FixturePlan, record: Mapping[str, Any], universe: Mapping[str, ClassUniverse]) -> None:
        self.plans[(plan.seed, plan.overlap_index)] = plan
        self.records[(plan.seed, plan.overlap_index)] = dict(record)
        self.universes[plan.seed] = dict(universe)

    def member(self, seed: int, overlap_index: int, company: str, label: str) -> Member:
        record = self.records[(seed, overlap_index)]["documents"][company]
        baseline = record["v1"]["history_id"]
        return Member(
            company=company, company_id=record["company_id"], document_id=record["document_id"],
            version_id=record[label]["history_id"], label=label,
            key=(seed, overlap_index, company, label),
            baseline_version_id=baseline if label == "v2" else "",
        )

    def members(self, seed: int, overlap_index: int, companies: Sequence[str], label: str = "v1") -> list[Member]:
        return [self.member(seed, overlap_index, company, label) for company in companies]

    def expected(self, members: Sequence[Member], class_uri: str):
        documents = [self.plans[(m.key[0], m.key[1])].document(m.company, m.label) for m in members]
        return expected_table(documents, class_uri)

    def class_by_label(self, seed: int) -> dict[str, str]:
        return class_labels(self.universes[seed])


@dataclass(frozen=True)
class Scenario:
    seed: int
    overlap_index: int
    company_count: int
    class_uri: str
    class_index: int

    @property
    def identifier(self) -> str:
        return f"{self.seed}-o{self.overlap_index}-n{self.company_count}-c{self.class_index:03d}"


def base_scenarios(book: PlanBook, *, company_counts: Sequence[int], class_limit: int | None = None) -> Iterator[Scenario]:
    for (seed, overlap_index) in sorted(book.plans):
        classes = list(book.universes[seed])[: class_limit or None]
        for count in company_counts:
            for index, class_uri in enumerate(classes):
                yield Scenario(seed, overlap_index, count, class_uri, index)


def scenario_members(book: PlanBook, scenario: Scenario, label: str = "v1") -> list[Member]:
    plan = book.plans[(scenario.seed, scenario.overlap_index)]
    return book.members(scenario.seed, scenario.overlap_index, plan.scenario_companies(scenario.company_count), label)


def realised_overlap(book: PlanBook, scenario: Scenario) -> tuple[float | None, bool]:
    """Mean pairwise Jaccard of the scenario's selections, and whether the target level was realisable."""
    plan = book.plans[(scenario.seed, scenario.overlap_index)]
    universe = book.universes[scenario.seed][scenario.class_uri]
    companies = plan.scenario_companies(scenario.company_count)
    selections = []
    for company in companies:
        document = plan.document(company, "v1")
        selections.append({row.pca_uri for kind in KINDS for row in document.held(scenario.class_uri, kind)})
    feasible = all(
        realisable(len(universe.terms(kind)), scenario.company_count, plan.overlap) for kind in KINDS
    )
    return pairwise_jaccard(selections), feasible


# --------------------------------------------------------------------------
# One base scenario
# --------------------------------------------------------------------------

def evaluate_base_scenario(
    s1: Comparator, s2: Comparator, book: PlanBook, scenario: Scenario, config: Mapping[str, Any],
    *, adjacent_class: str | None = None, determinism: bool = True,
) -> tuple[dict[str, Any], Ledger, dict[str, dict[str, Any]]]:
    """Run one scenario on both surfaces: the alignment metrics, relations MR1, MR6, MR7, MR8 and MR9.

    The live study runs MR9 over groups of scenarios (``determinism_groups``) and passes ``determinism=False``.
    """
    sampling = config["sampling"]
    members = scenario_members(book, scenario)
    expected = book.expected(members, scenario.class_uri)
    ledger = Ledger()
    results: dict[str, dict[str, Any]] = {}
    tables = {}
    sources = {}
    for comparator in (s1, s2):
        sources[comparator.name] = comparator.compare_class(members, scenario.class_uri)
        table = sources[comparator.name].tables.get(scenario.class_uri)
        tables[comparator.name] = table
        if table is None:
            from validation.common.ro5_model import ClassTable
            table = tables[comparator.name] = ClassTable()
        results[comparator.name] = compare_tables(table, expected)
    agree = tables[s1.name].flat() == tables[s2.name].flat()

    for comparator in (s1, s2):
        source = sources[comparator.name]
        check_mr1(comparator, members, scenario.class_uri, ledger, scenario.identifier, source)
        check_mr6(comparator, members, scenario.class_uri, book.expected, ledger, scenario.identifier, source)
        check_mr7(comparator, members, scenario.class_uri, ledger, scenario.identifier, source)
        if determinism and scenario.class_index % int(sampling["determinism_every"]) == 0:
            check_mr9(comparator, members, scenario.class_uri, ledger, scenario.identifier)
        if adjacent_class is not None:
            check_mr8(comparator, members, scenario.class_uri, adjacent_class, ledger, scenario.identifier)

    jaccard, feasible = realised_overlap(book, scenario)
    row = {
        "scenario": scenario.identifier, "seed": scenario.seed, "overlap_index": scenario.overlap_index,
        "company_count": scenario.company_count, "class_uri": scenario.class_uri,
        "rows_expected": results[s1.name]["keys_expected"], "absent_expected": results[s1.name]["absent_expected"],
        "s1_equal": results[s1.name]["equal"], "s2_equal": results[s2.name]["equal"], "surfaces_agree": agree,
        "realised_jaccard": "" if jaccard is None else round(jaccard, 4), "feasible": feasible,
        "s1_absent_observed": results[s1.name]["absent_observed"], "s2_absent_observed": results[s2.name]["absent_observed"],
        "name_ties": expected.name_ties(),
    }
    return row, ledger, results


# --------------------------------------------------------------------------
# Batching: the same requests, fewer round trips
# --------------------------------------------------------------------------

def s2_priming_plan(
    book: PlanBook, scenarios: Sequence[Scenario], follow_ups: Sequence[tuple[int, int, str, str, str, int]],
) -> list[tuple[list[Member], list[str]]]:
    """Every (company selection, classes) the S2 relations ask for with the plain request shape.

    Base scenarios need the selection, its reversal (MR1) and, from three companies, the first pair (MR7).
    A follow-up needs the base selection, the follow-up selection and the identity pairs (MR2 to MR5).
    MR8 and MR9 are not primed: they send their own requests.
    """
    wanted: dict[Any, tuple[list[Member], dict[str, None]]] = {}

    def want(members: Sequence[Member], class_uri: str) -> None:
        entry = wanted.setdefault(member_key(members), (list(members), {}))
        entry[1].setdefault(class_uri)

    for scenario in scenarios:
        members = scenario_members(book, scenario)
        want(members, scenario.class_uri)
        want(list(reversed(members)), scenario.class_uri)
        if len(members) >= 3:
            want(members[:2], scenario.class_uri)
    for seed, overlap_index, company, class_uri, stratum, _index in follow_ups:
        order = book.plans[(seed, overlap_index)].company_order
        position = order.index(company)
        companions = [order[(position + 1) % len(order)], order[(position + 2) % len(order)]]
        base = book.members(seed, overlap_index, [company, *companions], "v1")
        follow = [book.member(seed, overlap_index, company, "v2"), *base[1:]]
        want(base, class_uri)
        want(follow, class_uri)
        want([base[0], base[0]], class_uri)
        if stratum == "unchanged":
            want([base[0], follow[0]], class_uri)
    return [(members, list(classes)) for members, classes in wanted.values()]


def prime_s2(
    s2: Any, plan: Sequence[tuple[Sequence[Member], Sequence[str]]], classes_per_request: int,
    run: Callable[[Sequence[Any], Callable[[Any], Any]], Any] | None = None,
) -> int:
    """Send the priming plan in chunks of ``classes_per_request`` classes; returns the requests sent."""
    chunks = [
        (members, classes[start:start + classes_per_request])
        for members, classes in plan for start in range(0, len(classes), classes_per_request)
    ]
    worker = lambda chunk: s2.prime(chunk[0], chunk[1])
    if run is None:
        for chunk in chunks:
            worker(chunk)
    else:
        run(chunks, worker)
    return len(chunks)


def determinism_groups(
    book: PlanBook, scenarios: Sequence[Scenario], every: int,
) -> list[tuple[list[Member], list[str], list[str]]]:
    """The sampled MR9 scenarios grouped by company selection: (members, classes, scenario ids)."""
    groups: dict[Any, tuple[list[Member], list[str], list[str]]] = {}
    for scenario in scenarios:
        if scenario.class_index % every != 0:
            continue
        members = scenario_members(book, scenario)
        entry = groups.setdefault(member_key(members), (members, [], []))
        entry[1].append(scenario.class_uri)
        entry[2].append(scenario.identifier)
    return list(groups.values())


def evaluate_determinism(
    comparators: Sequence[Comparator], group: tuple[Sequence[Member], Sequence[str], Sequence[str]],
) -> Ledger:
    members, classes, identifiers = group
    ledger = Ledger()
    for comparator in comparators:
        check_mr9_group(comparator, members, classes, ledger, identifiers)
    return ledger


def aggregate_alignment(per_surface: Iterable[Mapping[str, Mapping[str, Any]]], surface: str) -> dict[str, Any]:
    totals: Counter = Counter()
    scenarios = 0
    for results in per_surface:
        scenarios += 1
        for key, value in results[surface].items():
            if isinstance(value, bool):
                totals[key] += int(value)
            else:
                totals[key] += value
    def ratio(numerator: int, denominator: int) -> float | None:
        return numerator / denominator if denominator else None
    gap_tp, gap_fp = totals["absent_true_positive"], totals["absent_false_positive"]
    return {
        "scenarios": scenarios,
        "scenarios_equal": totals["equal"],
        "key_precision": ratio(totals["keys_matched"], totals["keys_observed"]),
        "key_recall": ratio(totals["keys_matched"], totals["keys_expected"]),
        "absent_cells_expected": totals["absent_expected"],
        "gap_recall": ratio(gap_tp, totals["absent_expected"]),
        "gap_precision": ratio(gap_tp, gap_tp + gap_fp),
        "absent_cells_wrongly_rendered": totals["absent_expected"] - gap_tp,
        "n_a_on_present_cells": gap_fp,
        "cell_fidelity": ratio(totals["mapped_matching"], totals["mapped_cells"]),
        "mapped_cells": totals["mapped_cells"],
        "blank_cells_expected": totals["blank_expected"],
        "blank_cells_correct": totals["blank_matching"],
        "cell_mismatches": totals["cell_mismatches"],
    }


# --------------------------------------------------------------------------
# Follow-up scenarios (relations that need a new save)
# --------------------------------------------------------------------------

def follow_up_sample(
    book: PlanBook, *, per_stratum: int, class_limit: int | None = None,
) -> Iterator[tuple[int, int, str, str, str, int]]:
    """(seed, overlap, company, class, stratum, index) for a seeded sample of each stratum."""
    from validation.common.ro5_model import keyed_order

    for (seed, overlap_index) in sorted(book.plans):
        plan = book.plans[(seed, overlap_index)]
        for company in COMPANIES:
            by_stratum: dict[str, list[str]] = defaultdict(list)
            for class_uri, stratum in plan.strata[company].items():
                by_stratum[stratum].append(class_uri)
            for stratum in ("addition", "rename", "unchanged"):
                pool = keyed_order(by_stratum[stratum], lambda uri: uri, seed, overlap_index, company, stratum, "sample")
                for index, class_uri in enumerate(pool[:per_stratum][: class_limit or None]):
                    yield seed, overlap_index, company, class_uri, stratum, index


def evaluate_follow_up(
    comparators: Sequence[Comparator], book: PlanBook, item: tuple[int, int, str, str, str, int],
) -> Ledger:
    seed, overlap_index, company, class_uri, stratum, index = item
    plan = book.plans[(seed, overlap_index)]
    order = plan.company_order
    position = order.index(company)
    companions = [order[(position + 1) % len(order)], order[(position + 2) % len(order)]]
    base = book.members(seed, overlap_index, [company, *companions], "v1")
    follow = [book.member(seed, overlap_index, company, "v2"), *base[1:]]
    added = plan.additions[company].get(class_uri) if stratum == "addition" else None
    added_cell = None
    if added is not None:
        added_cell = ((added.section, added.pca_uri), added.cell())
    ledger = Ledger()
    identifier = f"{seed}-o{overlap_index}-{company[-1]}-{stratum}-{index:02d}"
    for comparator in comparators:
        check_follow_up(comparator, base, follow, class_uri, stratum, added_cell, book.expected, ledger, identifier)
        check_identity(comparator, base[0], base[0], class_uri, ledger, identifier)
        if stratum == "unchanged":
            check_identity(comparator, base[0], follow[0], class_uri, ledger, identifier)
    if stratum == "addition" and added is None:
        ledger.samples["addition_infeasible"] += 1
    ledger.samples[f"follow_up_{stratum}"] += 1
    return ledger


# --------------------------------------------------------------------------
# Seeded fault sensitivity
# --------------------------------------------------------------------------

def fault_counts(
    fetch: Callable[[str, str], Mapping[str, Any]], book: PlanBook, config: Mapping[str, Any],
    scenarios: Sequence[Scenario], follow_ups: Sequence[tuple[int, int, str, str, str, int]],
    adjacent: Mapping[str, str],
) -> tuple[dict[str, dict[str, int]], dict[str, dict[str, int]]]:
    """Run every relation against each seeded fault; return the kills and the tests per relation.

    The counters are plain sums over scenarios, so shards that each ran part of the sample can be
    added together before ``fault_scores`` turns them into mutation scores.
    """
    faults = [item["id"] for item in config["seeded_faults"]]
    core = list(config["relations"]["core_comparison"])
    kills: dict[str, dict[str, int]] = {}
    tests: dict[str, dict[str, int]] = {}
    for fault in [None, *faults]:
        comparator = S1Comparator(fetch, fault)
        ledger = Ledger()
        for scenario in scenarios:
            members = scenario_members(book, scenario)
            identifier = scenario.identifier
            check_mr1(comparator, members, scenario.class_uri, ledger, identifier)
            check_mr6(comparator, members, scenario.class_uri, book.expected, ledger, identifier)
            check_mr7(comparator, members, scenario.class_uri, ledger, identifier)
            other = adjacent.get(scenario.class_uri)
            if other:
                check_mr8(comparator, members, scenario.class_uri, other, ledger, identifier)
        for item in follow_ups:
            ledger.merge(evaluate_follow_up([comparator], book, item))
        key = fault or "reference"
        kills[key] = {relation: ledger.violation_count(relation) for relation in core}
        tests[key] = {relation: ledger.test_count(relation) for relation in core}
    return kills, tests


def fault_scores(
    kills: Mapping[str, Mapping[str, int]], tests: Mapping[str, Mapping[str, int]], config: Mapping[str, Any],
) -> dict[str, Any]:
    from validation.common.ro5_relations import mutation_scores

    faults = [item["id"] for item in config["seeded_faults"]]
    equivalent = [item["id"] for item in config["equivalent_faults"]]
    core = list(config["relations"]["core_comparison"])
    scores = mutation_scores({k: v for k, v in kills.items() if k != "reference"},
                             {k: v for k, v in tests.items() if k != "reference"}, faults, equivalent, core)
    return {"kills": dict(kills), "tests": dict(tests), "scores": scores,
            "reference_violations": sum(kills["reference"].values())}


def fault_sensitivity(
    fetch: Callable[[str, str], Mapping[str, Any]], book: PlanBook, config: Mapping[str, Any],
    scenarios: Sequence[Scenario], follow_ups: Sequence[tuple[int, int, str, str, str, int]],
    adjacent: Mapping[str, str],
) -> dict[str, Any]:
    """Run every relation against each seeded fault of the reference comparator."""
    kills, tests = fault_counts(fetch, book, config, scenarios, follow_ups, adjacent)
    return fault_scores(kills, tests, config)


def stratified_sample(items: Sequence[Any], size: int) -> list[Any]:
    """Evenly spaced picks, so every seed, overlap and company count is represented."""
    if len(items) <= size:
        return list(items)
    step = len(items) / size
    return [items[int(index * step)] for index in range(size)]


def relation_table(ledger: Ledger, relations: Sequence[str], surfaces: Sequence[str]) -> list[dict[str, Any]]:
    return [
        {"relation": relation, "surface": surface, "tests": ledger.test_count(relation, surface),
         "violations": ledger.violation_count(relation, surface)}
        for relation in relations for surface in surfaces
    ]



def compare_verdict(metrics: Mapping[str, Any]) -> str:
    surfaces = metrics.get("surfaces", {})
    failures = bool(metrics.get("core_relation_violations")) or bool(metrics.get("reference_fault_violations"))
    for surface in surfaces.values():
        for key in ("key_precision", "key_recall", "gap_recall", "gap_precision", "cell_fidelity"):
            value = surface.get(key)
            if value is not None and value < 1.0:
                failures = True
    agreement = metrics.get("surface_agreement", {})
    if agreement.get("scenarios") and agreement.get("agree") != agreement.get("scenarios"):
        failures = True
    if failures:
        return "not_supported"
    if metrics.get("shortened") or not metrics.get("scenarios"):
        return "pending"
    if (
        metrics.get("non_diagnostic_relations") or metrics.get("edge_expectation_failures")
        or not metrics.get("follow_up_scenarios")
    ):
        return "partially_supported"
    return "supported"
