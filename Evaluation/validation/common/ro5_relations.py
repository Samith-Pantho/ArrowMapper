"""RO5 comparators, metamorphic relations and seeded comparator faults.

A relation is written in the three-part form: a follow-up input derived from a
source input, the output relation it must satisfy, and the function under test,
which here is a *comparator* with one adapter per surface:

* S1 -- the three comparison data endpoints, joined by this evaluation's own
  code;
* S2 -- the server's CSV export, read back by this evaluation's own parser.

The application is frozen, so the seeded faults of section 10.10 are injected into
the S1 reference comparator, which is the code the relations are also written
against. They measure how much each relation can detect, not how good the
application is.
"""

from __future__ import annotations

import threading
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, Sequence

from validation.common.ro5_model import (
    ACTIVITY, KINDS, NA, QUALITY, ClassTable, Member, RowKey, absent_cell, blank_cell,
    compare_tables, join_s1, occurrences, parse_comparison_csv,
)

FaultId = str
Fetch = Callable[[str, str], Mapping[str, Any]]


@dataclass
class CompareResult:
    tables: dict[str, ClassTable]
    raw: bytes | None = None
    status: int = 200


def member_key(members: Sequence[Member]) -> tuple[tuple[str, str, str], ...]:
    """The identity of a request's company selection, in order."""
    return tuple((member.company_id, member.document_id, member.version_id) for member in members)


class Comparator:
    name = "comparator"

    def compare(self, members: Sequence[Member], class_uris: Sequence[str]) -> CompareResult:
        raise NotImplementedError

    def compare_class(self, members: Sequence[Member], class_uri: str) -> CompareResult:
        """One class for these members; a surface may answer from a batch it already requested."""
        return self.compare(members, [class_uri])


# --------------------------------------------------------------------------
# Surface S1: the data endpoints and the evaluation-side join
# --------------------------------------------------------------------------

class S1Comparator(Comparator):
    """The comparison data endpoints joined by the evaluation, optionally with a seeded fault."""

    def __init__(self, fetch: Fetch, fault: FaultId | None = None) -> None:
        self.fetch = fetch
        self.fault = fault
        self.name = "S1" if fault is None else f"S1+{fault}"

    def compare(self, members: Sequence[Member], class_uris: Sequence[str]) -> CompareResult:
        members = self._members(members)
        tables: dict[str, ClassTable] = {}
        previous: ClassTable | None = None
        for class_uri in class_uris:
            data = [self.fetch(self._version(member), class_uri) for member in members]
            table = join_s1(members, data)
            table = self._apply(table, members, previous)
            tables[class_uri] = table
            previous = table
        return CompareResult(tables)

    def _version(self, member: Member) -> str:
        if self.fault == "F9" and member.label == "v2" and member.baseline_version_id:
            return member.baseline_version_id      # F9: the saved change is never applied
        return member.version_id

    def _members(self, members: Sequence[Member]) -> list[Member]:
        ordered = list(members)
        if self.fault == "F5":
            ordered = sorted(ordered, key=lambda member: member.company)
        if self.fault == "F10":
            ordered = ordered[:1]
        return ordered

    def _apply(self, table: ClassTable, members: Sequence[Member], previous: ClassTable | None) -> ClassTable:
        fault = self.fault
        if fault is None or fault in {"F5", "F9", "F10"}:
            return table
        first_two = occurrences([member.company for member in members])[:2]
        result = ClassTable(cells={key: dict(cells) for key, cells in table.cells.items()},
                            order=list(table.order), names=dict(table.names))
        if fault == "F1":
            rekeyed = ClassTable()
            for (section, uri) in table.order:
                name = table.names[(section, uri)]
                key = (section, name)
                rekeyed.cells[key] = dict(table.cells[(section, uri)])
                rekeyed.order.append(key)
                rekeyed.names[key] = name
            return rekeyed
        if fault in {"F2", "F7"}:
            for key in list(result.order):
                held = sum(1 for cell in result.cells[key].values() if not all(value == NA for value in cell))
                total = len(result.cells[key])
                drop = held == 1 if fault == "F2" else held != total
                if drop:
                    result.order.remove(key)
                    result.cells.pop(key)
                    result.names.pop(key, None)
            return result
        if fault == "F3":
            for key, cells in result.cells.items():
                for cell_key, cell in cells.items():
                    if all(value == NA for value in cell):
                        cells[cell_key] = blank_cell(key[0])
            return result
        if fault == "F4" and len(first_two) == 2:
            for cells in result.cells.values():
                cells[first_two[0]], cells[first_two[1]] = cells[first_two[1]], cells[first_two[0]]
            return result
        if fault == "F6" and previous is not None and previous.order:
            leaked = previous.order[-1]
            result.cells[leaked] = dict(previous.cells[leaked])
            result.order.append(leaked)
            result.names[leaked] = previous.names.get(leaked, "")
            return result
        if fault == "F8" and len(first_two) == 2 and result.order:
            for kind in KINDS:
                key = next((item for item in result.order if item[0] == kind), None)
                if key is not None:
                    result.cells[key][first_two[1]] = result.cells[key][first_two[0]]
            return result
        return result


# --------------------------------------------------------------------------
# Surface S2: the server's CSV export
# --------------------------------------------------------------------------

class S2Comparator(Comparator):
    name = "S2"

    def __init__(self, export: Callable[[list[dict[str, str]]], Mapping[str, Any]], class_by_label: Mapping[str, str]) -> None:
        self.export = export
        self.class_by_label = dict(class_by_label)
        self.primed: dict[tuple[Any, str], CompareResult] = {}
        self.requests = 0
        self._lock = threading.Lock()

    def prime(self, members: Sequence[Member], class_uris: Sequence[str]) -> int:
        """Request several classes for one company selection in a single export and keep each class block.

        The server builds every class block on its own, so the blocks equal the single-class exports;
        MR8 checks that on real single-class requests, and every primed scenario is also graded against
        the generator's expected table, so a block that differed would show up as a mismatch.
        """
        result = self.compare(members, class_uris)
        if result.status != 200:
            return 0
        key = member_key(members)
        with self._lock:
            for class_uri in class_uris:
                table = result.tables.get(class_uri, ClassTable())
                self.primed[(key, class_uri)] = CompareResult({class_uri: table}, raw=None, status=result.status)
        return 1

    def compare_class(self, members: Sequence[Member], class_uri: str) -> CompareResult:
        primed = self.primed.get((member_key(members), class_uri))
        return primed if primed is not None else self.compare(members, [class_uri])

    def compare(self, members: Sequence[Member], class_uris: Sequence[str]) -> CompareResult:
        items = [
            {"company_id": member.company_id, "document_id": member.document_id,
             "version_id": member.version_id, "class_uri": class_uri}
            for class_uri in class_uris for member in members
        ]
        with self._lock:
            self.requests += 1
        response = self.export(items)
        raw = response.get("bytes") or str(response.get("text", "")).encode("utf-8")
        tables = parse_comparison_csv(str(response.get("text", "")), self.class_by_label)
        return CompareResult(tables, raw=raw, status=int(response.get("status_code", 200)))


# --------------------------------------------------------------------------
# Relation bookkeeping
# --------------------------------------------------------------------------

@dataclass
class Ledger:
    """Tests run and violations found, per relation and surface."""

    tests: Counter = field(default_factory=Counter)
    violations: list[dict[str, Any]] = field(default_factory=list)
    name_tie_variations: int = 0
    samples: Counter = field(default_factory=Counter)

    def check(self, relation: str, surface: str, scenario: str, holds: bool, detail: str = "") -> bool:
        self.tests[(relation, surface)] += 1
        if not holds:
            self.violations.append({"relation": relation, "surface": surface, "scenario": scenario, "detail": detail[:300]})
        return holds

    def violation_count(self, relation: str, surface: str | None = None) -> int:
        return sum(1 for item in self.violations
                   if item["relation"] == relation and (surface is None or item["surface"] == surface))

    def test_count(self, relation: str, surface: str | None = None) -> int:
        return sum(count for (name, where), count in self.tests.items()
                   if name == relation and (surface is None or where == surface))

    def merge(self, other: "Ledger") -> None:
        self.tests.update(other.tests)
        self.violations.extend(other.violations)
        self.name_tie_variations += other.name_tie_variations
        self.samples.update(other.samples)

    def to_dict(self) -> dict[str, Any]:
        """What a shard writes: JSON has no tuple keys, so the test counters become triples."""
        return {
            "tests": [[relation, surface, count] for (relation, surface), count in self.tests.items()],
            "violations": list(self.violations),
            "name_tie_variations": self.name_tie_variations,
            "samples": dict(self.samples),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Ledger":
        ledger = cls()
        for relation, surface, count in data["tests"]:
            ledger.tests[(relation, surface)] += count
        ledger.violations.extend(data["violations"])
        ledger.name_tie_variations = int(data["name_tie_variations"])
        ledger.samples.update(data["samples"])
        return ledger


def differing_cells(left: ClassTable, right: ClassTable) -> list[Any]:
    a, b = left.flat(), right.flat()
    return sorted(set(a) ^ set(b) | {key for key in set(a) & set(b) if a[key] != b[key]}, key=str)[:5]


def _table(result: CompareResult, class_uri: str) -> ClassTable:
    return result.tables.get(class_uri, ClassTable())


ExpectedFor = Callable[[Sequence[Member], str], ClassTable]


# --------------------------------------------------------------------------
# Relations that need no new save
# --------------------------------------------------------------------------

def check_mr1(
    comparator: Comparator, members: Sequence[Member], class_uri: str, ledger: Ledger, scenario: str,
    source_result: CompareResult | None = None,
) -> None:
    source = _table(source_result or comparator.compare_class(members, class_uri), class_uri)
    follow = _table(comparator.compare_class(list(reversed(members)), class_uri), class_uri)
    ledger.check("MR1", comparator.name, scenario, source.flat() == follow.flat(),
                 f"cells differ: {differing_cells(source, follow)}")


def check_mr6(
    comparator: Comparator, members: Sequence[Member], class_uri: str, expected_for: ExpectedFor,
    ledger: Ledger, scenario: str, source_result: CompareResult | None = None,
) -> None:
    table = _table(source_result or comparator.compare_class(members, class_uri), class_uri)
    expected = expected_for(members, class_uri)
    union_ok = table.keys() == expected.keys()
    absent_ok = table.absent_count() == expected.absent_count()
    unique_ok = not table.has_duplicate_rows()
    ledger.check(
        "MR6", comparator.name, scenario, union_ok and absent_ok and unique_ok,
        f"union_ok={union_ok} absent {table.absent_count()} vs {expected.absent_count()} unique={unique_ok}",
    )


def check_mr7(
    comparator: Comparator, members: Sequence[Member], class_uri: str, ledger: Ledger, scenario: str,
    source_result: CompareResult | None = None,
) -> None:
    if len(members) < 3:
        return
    pair = list(members[:2])
    full = _table(source_result or comparator.compare_class(members, class_uri), class_uri)
    direct = _table(comparator.compare_class(pair, class_uri), class_uri)
    wanted = {(pair[0].company, 0), (pair[1].company, 0)}
    projected = ClassTable()
    for key, cells in full.cells.items():
        kept = {cell_key: cell for cell_key, cell in cells.items() if cell_key in wanted}
        if all(all(value == NA for value in cell) for cell in kept.values()):
            continue
        projected.cells[key] = kept
    ledger.check("MR7", comparator.name, scenario, projected.flat() == direct.flat(),
                 f"cells differ: {differing_cells(projected, direct)}")


def check_mr8(
    comparator: Comparator, members: Sequence[Member], class_x: str, class_y: str, ledger: Ledger, scenario: str,
) -> None:
    combined = comparator.compare(members, [class_x, class_y])
    separate_x = comparator.compare(members, [class_x])
    separate_y = comparator.compare(members, [class_y])
    ok = (
        _table(combined, class_x).flat() == _table(separate_x, class_x).flat()
        and _table(combined, class_y).flat() == _table(separate_y, class_y).flat()
        and not _table(combined, class_x).has_duplicate_rows()
        and not _table(combined, class_y).has_duplicate_rows()
    )
    ledger.check("MR8", comparator.name, scenario, ok, "combined and separate class blocks differ")


def check_mr9(comparator: Comparator, members: Sequence[Member], class_uri: str, ledger: Ledger, scenario: str) -> None:
    check_mr9_group(comparator, members, [class_uri], ledger, [scenario])


def check_mr9_group(
    comparator: Comparator, members: Sequence[Member], class_uris: Sequence[str], ledger: Ledger,
    scenarios: Sequence[str],
) -> None:
    """Send the same request twice for several classes at once; each class is one MR9 test."""
    first = comparator.compare(members, class_uris)
    second = comparator.compare(members, class_uris)
    same_bytes = first.raw is None or first.raw == second.raw
    explained = same_bytes
    outcomes: list[bool] = []
    for class_uri in class_uris:
        table_a, table_b = _table(first, class_uri), _table(second, class_uri)
        identical = table_a.flat() == table_b.flat() and table_a.order == table_b.order
        if not identical:
            explained = True
            if table_a.flat() == table_b.flat() and table_a.name_ties():
                ledger.name_tie_variations += 1      # row order of equal PCA names may vary (fact 6)
                identical = True
        outcomes.append(identical)
    if not explained and outcomes:
        outcomes[0] = False                          # the bytes differ and no class table accounts for it
    for holds, scenario in zip(outcomes, scenarios):
        ledger.check("MR9", comparator.name, scenario, holds, "two identical requests gave different output")


# --------------------------------------------------------------------------
# Relations that need a new save (follow-up versions)
# --------------------------------------------------------------------------

def check_identity(
    comparator: Comparator, version_a: Member, version_b: Member, class_uri: str, ledger: Ledger, scenario: str,
) -> None:
    """The same version twice, or the same content saved again: two equal groups with no N/A."""
    table = _table(comparator.compare_class([version_a, version_b], class_uri), class_uri)
    keys = sorted({cell_key for cells in table.cells.values() for cell_key in cells})
    equal = len(keys) == 2 and all(
        cells.get(keys[0]) == cells.get(keys[1]) and not all(value == NA for value in cells.get(keys[0], ("",)))
        for cells in table.cells.values()
    )
    ledger.check("MR3", comparator.name, scenario, equal, f"groups differ or contain N/A: {len(table.cells)} rows")


def check_follow_up(
    comparator: Comparator, base_members: Sequence[Member], follow_members: Sequence[Member], class_uri: str,
    stratum: str, added_cell: tuple[RowKey, tuple[str, ...]] | None, expected_for: ExpectedFor,
    ledger: Ledger, scenario: str,
) -> None:
    """MR2, MR4 and MR5: replace one company's version with its follow-up and compare the tables."""
    source = _table(comparator.compare_class(base_members, class_uri), class_uri)
    follow = _table(comparator.compare_class(follow_members, class_uri), class_uri)
    changed = base_members[0].company
    changed_key = (changed, 0)

    if stratum == "unchanged" or (stratum == "addition" and added_cell is None):
        ledger.check("MR2", comparator.name, scenario, source.flat() == follow.flat(),
                     f"cells differ: {differing_cells(source, follow)}")
        return

    if stratum == "rename":
        expected = expected_for(follow_members, class_uri)
        others_equal = all(
            follow.cells.get(key, {}).get(cell_key) == cell
            for key, cells in source.cells.items() for cell_key, cell in cells.items() if cell_key != changed_key
        )
        ok = follow.keys() == source.keys() and others_equal and follow.flat() == expected.flat()
        ledger.check("MR5", comparator.name, scenario, ok, f"cells differ: {differing_cells(follow, expected)}")
        return

    # addition
    assert added_cell is not None
    key, cell = added_cell
    flat = source.flat()
    new_to_union = key not in source.cells
    expected_flat = dict(flat)
    cell_keys = sorted({k for cells in follow.cells.values() for k in cells})
    if new_to_union:
        for cell_key in cell_keys:
            expected_flat[(key[0], key[1], cell_key[0], cell_key[1])] = (
                cell if cell_key == changed_key else absent_cell(key[0])
            )
    else:
        expected_flat[(key[0], key[1], changed_key[0], changed_key[1])] = cell
    expected_keys = source.keys() | {key}
    ok = follow.keys() == expected_keys and follow.flat() == expected_flat
    ledger.check("MR4", comparator.name, scenario, ok,
                 f"new_to_union={new_to_union}; cells differ against the expected single change")


# --------------------------------------------------------------------------
# Sensitivity of the relations to seeded faults
# --------------------------------------------------------------------------

def non_diagnostic_relations(per_relation: Mapping[str, Mapping[str, Any]], invariance_only: Sequence[str]) -> list[str]:
    """Relations that killed no fault, leaving out the invariance-only ones, which are not asked to."""
    return [name for name, item in per_relation.items() if not item["diagnostic"] and name not in set(invariance_only)]


def mutation_scores(
    kills: Mapping[str, Mapping[str, int]], tests: Mapping[str, Mapping[str, int]],
    faults: Sequence[str], equivalent: Sequence[str], relations: Sequence[str],
) -> dict[str, Any]:
    """MS(t) = Mk / (Mt - Me), the per-relation form, and the fault detection ratio per relation."""
    live = [fault for fault in faults if fault not in set(equivalent)]
    killed_by_suite = [fault for fault in live if any(kills.get(fault, {}).get(relation, 0) for relation in relations)]
    per_relation: dict[str, Any] = {}
    for relation in relations:
        killed = [fault for fault in live if kills.get(fault, {}).get(relation, 0)]
        per_relation[relation] = {
            "mutation_score": len(killed) / len(live) if live else None,
            "killed": killed,
            "diagnostic": bool(killed),
            "fault_detection_ratio": {
                fault: (kills.get(fault, {}).get(relation, 0) / tests[fault][relation]
                        if tests.get(fault, {}).get(relation) else None)
                for fault in live
            },
        }
    return {
        "suite_mutation_score": len(killed_by_suite) / len(live) if live else None,
        "mutants_total": len(faults), "mutants_equivalent": list(equivalent), "mutants_killed": killed_by_suite,
        "per_relation": per_relation,
    }


__all__ = [
    "Comparator", "CompareResult", "S1Comparator", "S2Comparator", "Ledger",
    "check_mr1", "check_mr6", "check_mr7", "check_mr8", "check_mr9", "check_mr9_group", "member_key", "check_identity", "check_follow_up",
    "mutation_scores", "compare_tables",
]
