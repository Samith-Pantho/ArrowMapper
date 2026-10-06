"""Independent RO5 model: fixture plans, expected alignment, tables and the CSV reader.

This module contains no imports from ``backend.app`` and performs no I/O. Everything
here is a pure function of its arguments, so the expected alignment is computed from
the generator's own plan and never from the application, and the same functions run
live and in unit tests.

Vocabulary:

* a *plan* says which licensed properties each company selects in each class, and
  with which company-side values, before anything is saved;
* a *table* is the aligned result of one comparison: for every (section, PCA URI) a
  cell per company, which is a mapped tuple, blank (selected but unmapped), or
  ``N/A`` (absent);
* a *surface* is a place the alignment is computed: S1 is the comparison data
  endpoints plus an evaluation-side join, S2 is the server's CSV export.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
from dataclasses import dataclass, field, replace
from typing import Any, Callable, Iterable, Mapping, Sequence

COMPANIES = ("Company A", "Company B", "Company C", "Company D", "Company E")
LETTERS = {name: name.rsplit(" ", 1)[-1] for name in COMPANIES}
QUALITY, ACTIVITY = "quality", "activity"
KINDS = (QUALITY, ACTIVITY)
SECTION_TITLES = {QUALITY: "Quality Properties", ACTIVITY: "Activities"}
NA = "N/A"
DATA_TYPES = ("xsd:decimal", "xsd:integer", "xsd:string", "xsd:boolean", "xsd:float")
RETURN_TYPES = ("xsd:boolean", "xsd:string", "xsd:integer")
CELL_WIDTH = {QUALITY: 4, ACTIVITY: 3}
STATES = ("mapped", "unmapped", "uri_only")

Cell = tuple[str, ...]
CellKey = tuple[str, int]            # (company name, occurrence of that company in the request)
RowKey = tuple[str, str]             # (section kind, PCA URI)


def stable_int(*values: object) -> int:
    material = "\x1f".join(str(value) for value in values).encode("utf-8")
    return int.from_bytes(hashlib.sha256(material).digest()[:8], "big")


def keyed_order(items: Iterable[Any], key: Callable[[Any], Any], *salt: object) -> list[Any]:
    """A deterministic shuffle: the same items and salt always come out in the same order."""
    return sorted(items, key=lambda item: stable_int(*salt, key(item)))


def blank_cell(kind: str) -> Cell:
    return ("",) * CELL_WIDTH[kind]


def absent_cell(kind: str) -> Cell:
    return (NA,) * CELL_WIDTH[kind]


# --------------------------------------------------------------------------
# The property universe and the overlap rule
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class ClassUniverse:
    class_uri: str
    class_label: str
    qualities: tuple[Any, ...]       # OntologyTerm: uri, label
    activities: tuple[Any, ...]

    def terms(self, kind: str) -> tuple[Any, ...]:
        return self.qualities if kind == QUALITY else self.activities


def selection_size(count: int, companies: int) -> int:
    return max(1, count // companies) if count else 0


def core_size(size: int, overlap: float) -> int:
    return min(size, int(math.floor(overlap * size + 0.5)))


def select_properties(
    terms: Sequence[Any], *, seed: int, class_uri: str, kind: str, company_index: int,
    overlap: float, companies: int = 5,
) -> tuple[Any, ...]:
    """The properties one company selects of one kind in one class.

    ``k = max(1, floor(n / companies))`` properties each; a shared core of
    ``round(o * k)`` is common to all, and the remainder comes from the properties
    not yet taken, in a company-specific window, so the selections are disjoint
    apart from the core whenever ``n`` allows it.
    """
    count = len(terms)
    if not count:
        return ()
    ordered = keyed_order(terms, lambda term: term.uri, seed, class_uri, kind, "select")
    size = selection_size(count, companies)
    core = core_size(size, overlap)
    chosen = list(ordered[:core])
    rest = ordered[core:]
    own = size - core
    if own and rest:
        start = (company_index * own) % len(rest)
        chosen.extend(rest[(start + offset) % len(rest)] for offset in range(own))
    seen: set[str] = set()
    result = []
    for term in chosen:
        if term.uri not in seen:
            seen.add(term.uri)
            result.append(term)
    return tuple(result)


def realisable(count: int, companies: int, overlap: float) -> bool:
    """Can ``companies`` selections of the registered size be disjoint apart from the core?"""
    if not count:
        return True
    size = selection_size(count, companies)
    core = core_size(size, overlap)
    return core + companies * (size - core) <= count


def pairwise_jaccard(selections: Sequence[Iterable[str]]) -> float | None:
    sets = [set(item) for item in selections]
    values = []
    for index, left in enumerate(sets):
        for right in sets[index + 1:]:
            union = left | right
            values.append(len(left & right) / len(union) if union else 1.0)
    return sum(values) / len(values) if values else None


# --------------------------------------------------------------------------
# Row plans and document plans
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class RowPlan:
    section: str
    pca_uri: str                 # empty for a custom row
    pca_name: str
    state: str                   # mapped | unmapped | uri_only
    internal_name: str
    internal_uri: str
    internal_unit: str
    type_value: str              # data type for a quality, return type for an activity
    uom: str
    uom_symbol: str
    custom: bool
    row_id: str

    @property
    def expected_unit(self) -> str | None:
        """The PCA-side unit the export carries: persistence keeps the symbol, then the URI."""
        return (self.uom_symbol or self.uom or None) if self.section == QUALITY else None

    def cell(self) -> Cell:
        """What a comparison shows for this company's row."""
        if self.state != "mapped":
            return blank_cell(self.section)
        if self.section == QUALITY:
            return (self.internal_name, self.internal_uri, self.type_value, self.internal_unit)
        return (self.internal_name, self.internal_uri, self.type_value)

    def as_row(self) -> dict[str, Any]:
        if self.section == QUALITY:
            return {
                "id": self.row_id, "pcaName": self.pca_name, "pcaUri": self.pca_uri, "symbol": "",
                "uom": self.uom, "uomLabel": "", "uomSymbol": self.uom_symbol,
                "internalName": self.internal_name, "internalUri": self.internal_uri,
                "internalUnit": self.internal_unit, "dataType": self.type_value, "status": "",
            }
        return {
            "id": self.row_id, "pcaName": self.pca_name, "pcaUri": self.pca_uri,
            "internalName": self.internal_name, "internalUri": self.internal_uri,
            "returnType": self.type_value, "status": "",
        }


def token_name(seed: int, overlap_index: int, version: str, letter: str, tag: str, index: int, root: str = "ro5n") -> str:
    return f"{root}-{seed}-o{overlap_index}-{version}-{letter}-{tag}{index:05d}"


def token_uri(seed: int, overlap_index: int, version: str, letter: str, tag: str, index: int, root: str) -> str:
    return f"{root}/{seed}/o{overlap_index}/{version}/{letter}/{tag}{index:05d}"


@dataclass
class DocumentPlan:
    seed: int
    overlap_index: int
    company: str
    version: str                                   # "v1" | "v2"
    section_order: list[str]
    rows: dict[str, dict[str, list[RowPlan]]]      # class URI -> kind -> rows, in saved order

    def row_for(self, class_uri: str, kind: str, uri: str) -> RowPlan | None:
        for row in self.rows.get(class_uri, {}).get(kind, []):
            if row.pca_uri == uri and not row.custom:
                return row
        return None

    def held(self, class_uri: str, kind: str) -> list[RowPlan]:
        return [row for row in self.rows.get(class_uri, {}).get(kind, []) if not row.custom]

    def custom_rows(self, class_uri: str, kind: str) -> list[RowPlan]:
        return [row for row in self.rows.get(class_uri, {}).get(kind, []) if row.custom]

    def content_json(self, universe: Mapping[str, ClassUniverse]) -> dict[str, Any]:
        sections = []
        for index, class_uri in enumerate(self.section_order):
            info = universe[class_uri]
            by_kind = self.rows[class_uri]
            sections.append({
                "id": f"s-{self.version}-{index:03d}",
                "pcaClass": {
                    "pcaUri": class_uri, "pcaName": info.class_label,
                    "classUri": class_uri, "classLabel": info.class_label,
                },
                "qualities": [row.as_row() for row in by_kind.get(QUALITY, [])],
                "activities": [row.as_row() for row in by_kind.get(ACTIVITY, [])],
            })
        return {"sections": sections}

    def fingerprint(self) -> str:
        payload = {
            "order": self.section_order,
            "rows": {
                uri: {kind: [row.as_row() | {"state": row.state, "custom": row.custom} for row in rows]
                      for kind, rows in by_kind.items()}
                for uri, by_kind in sorted(self.rows.items())
            },
        }
        return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


@dataclass
class FixturePlan:
    seed: int
    overlap_index: int
    overlap: float
    company_order: list[str]
    v1: dict[str, DocumentPlan]
    v2: dict[str, DocumentPlan]
    strata: dict[str, dict[str, str]]                 # company -> class URI -> stratum
    additions: dict[str, dict[str, RowPlan | None]]   # company -> class URI -> added row (None when infeasible)
    custom_classes: list[str]

    def document(self, company: str, version: str) -> DocumentPlan:
        return (self.v1 if version == "v1" else self.v2)[company]

    def scenario_companies(self, count: int) -> list[str]:
        return list(self.company_order[:count])


def _state(seed: int, overlap_index: int, letter: str, class_uri: str, uri: str, config: Mapping[str, Any]) -> str:
    value = stable_int(seed, overlap_index, letter, class_uri, uri, "state")
    if value % int(config["unmapped_one_in"]) == 0:
        return "unmapped"
    if value % int(config["uri_only_one_in"]) == 0:
        return "uri_only"
    return "mapped"


def build_fixture_plan(
    seed: int, overlap_index: int, overlap: float, universe: Mapping[str, ClassUniverse],
    units: Callable[[str], tuple[str, str]], config: Mapping[str, Any], uri_root: str,
) -> FixturePlan:
    """The complete deterministic plan for one seed and overlap level: five documents and their follow-ups."""
    scenarios = config["scenarios"]
    generation = int(scenarios["generation_company_count"])
    classes = list(universe)
    company_order = keyed_order(COMPANIES, lambda name: name, seed, "company order")
    custom_classes = [
        uri for uri in keyed_order(classes, lambda uri: uri, seed, "custom classes")
    ][: int(scenarios["custom_row_classes_per_seed"])]
    v1: dict[str, DocumentPlan] = {}
    v2: dict[str, DocumentPlan] = {}
    strata: dict[str, dict[str, str]] = {}
    additions: dict[str, dict[str, RowPlan | None]] = {}

    for company_index, company in enumerate(COMPANIES):
        letter = LETTERS[company]
        counter = 0
        rows: dict[str, dict[str, list[RowPlan]]] = {}
        for class_uri in classes:
            info = universe[class_uri]
            by_kind: dict[str, list[RowPlan]] = {QUALITY: [], ACTIVITY: []}
            for kind in KINDS:
                selected = select_properties(
                    info.terms(kind), seed=seed, class_uri=class_uri, kind=kind,
                    company_index=company_index, overlap=overlap, companies=generation,
                )
                for term in selected:
                    counter += 1
                    by_kind[kind].append(_pca_row(
                        seed, overlap_index, letter, class_uri, kind, term, counter, "v1", units, scenarios, uri_root,
                    ))
            if class_uri in custom_classes:
                for kind in KINDS:
                    counter += 1
                    by_kind[kind].append(_custom_row(seed, overlap_index, letter, kind, counter, "v1", uri_root))
            rows[class_uri] = by_kind
        v1[company] = DocumentPlan(seed, overlap_index, company, "v1", list(classes), rows)

        document, assignment, added = _follow_up(
            v1[company], universe, units, scenarios, seed, overlap_index, letter, uri_root, counter,
        )
        v2[company] = document
        strata[company] = assignment
        additions[company] = added

    return FixturePlan(seed, overlap_index, overlap, company_order, v1, v2, strata, additions, custom_classes)


def _pca_row(
    seed: int, overlap_index: int, letter: str, class_uri: str, kind: str, term: Any, index: int,
    version: str, units: Callable[[str], tuple[str, str]], scenarios: Mapping[str, Any], uri_root: str,
    *, force_mapped: bool = False,
) -> RowPlan:
    state = "mapped" if force_mapped else _state(seed, overlap_index, letter, class_uri, term.uri, scenarios)
    tag = "q" if kind == QUALITY else "a"
    name = token_name(seed, overlap_index, version, letter, tag, index)
    uri = token_uri(seed, overlap_index, version, letter, tag, index, uri_root)
    unit = token_name(seed, overlap_index, version, letter, tag, index, root="ro5u")
    pool = DATA_TYPES if kind == QUALITY else RETURN_TYPES
    type_value = pool[stable_int(seed, overlap_index, letter, term.uri, "type") % len(pool)]
    uom, symbol = units(term.uri) if kind == QUALITY else ("", "")
    if state == "unmapped":
        name = uri = unit = type_value = ""
    elif state == "uri_only":
        name = unit = type_value = ""
        uri = token_uri(seed, overlap_index, version, letter, "u" + tag, index, uri_root)
    return RowPlan(
        section=kind, pca_uri=term.uri, pca_name=term.label, state=state, internal_name=name,
        internal_uri=uri, internal_unit=unit if kind == QUALITY else "", type_value=type_value,
        uom=uom, uom_symbol=symbol, custom=False, row_id=f"{letter}-{version}-{tag}{index:05d}",
    )


def _custom_row(seed: int, overlap_index: int, letter: str, kind: str, index: int, version: str, uri_root: str) -> RowPlan:
    tag = "x" if kind == QUALITY else "y"
    pool = DATA_TYPES if kind == QUALITY else RETURN_TYPES
    return RowPlan(
        section=kind, pca_uri="", pca_name="", state="mapped",
        internal_name=token_name(seed, overlap_index, version, letter, tag, index),
        internal_uri=token_uri(seed, overlap_index, version, letter, tag, index, uri_root),
        internal_unit=token_name(seed, overlap_index, version, letter, tag, index, root="ro5u") if kind == QUALITY else "",
        type_value=pool[stable_int(seed, overlap_index, letter, index, "custom type") % len(pool)],
        uom="-" if kind == QUALITY else "", uom_symbol="", custom=True,
        row_id=f"{letter}-{version}-{tag}{index:05d}",
    )


def _follow_up(
    base: DocumentPlan, universe: Mapping[str, ClassUniverse], units: Callable[[str], tuple[str, str]],
    scenarios: Mapping[str, Any], seed: int, overlap_index: int, letter: str, uri_root: str, counter: int,
) -> tuple[DocumentPlan, dict[str, str], dict[str, RowPlan | None]]:
    classes = list(base.section_order)
    shuffled = keyed_order(classes, lambda uri: uri, seed, overlap_index, letter, "strata")
    third = len(shuffled) // 3
    assignment: dict[str, str] = {}
    for position, class_uri in enumerate(shuffled):
        assignment[class_uri] = "addition" if position < third else "rename" if position < 2 * third else "unchanged"

    rows: dict[str, dict[str, list[RowPlan]]] = {}
    added: dict[str, RowPlan | None] = {}
    next_index = counter
    for class_uri in classes:
        by_kind = {kind: list(base.rows[class_uri][kind]) for kind in KINDS}
        stratum = assignment[class_uri]
        if stratum == "rename":
            for kind in KINDS:
                by_kind[kind] = [_renamed(row, seed, overlap_index, letter, uri_root) for row in by_kind[kind]]
        elif stratum == "addition":
            added[class_uri] = None
            preferred = QUALITY if stable_int(seed, class_uri, "addition kind") % 2 == 0 else ACTIVITY
            for kind in (preferred, ACTIVITY if preferred == QUALITY else QUALITY):
                held = {row.pca_uri for row in by_kind[kind] if not row.custom}
                free = [term for term in universe[class_uri].terms(kind) if term.uri not in held]
                if free:
                    term = keyed_order(free, lambda t: t.uri, seed, overlap_index, letter, class_uri, "addition")[0]
                    next_index += 1
                    row = _pca_row(
                        seed, overlap_index, letter, class_uri, kind, term, next_index, "v2", units, scenarios,
                        uri_root, force_mapped=True,
                    )
                    by_kind[kind].append(row)
                    added[class_uri] = row
                    break
        # The follow-up is saved with its rows in a seeded different order.
        for kind in KINDS:
            by_kind[kind] = keyed_order(by_kind[kind], lambda row: row.row_id, seed, overlap_index, letter, class_uri, kind, "rows")
        rows[class_uri] = by_kind
    order = keyed_order(classes, lambda uri: uri, seed, overlap_index, letter, "sections")
    document = DocumentPlan(seed, overlap_index, base.company, "v2", order, rows)
    return document, assignment, added


def _renamed(row: RowPlan, seed: int, overlap_index: int, letter: str, uri_root: str) -> RowPlan:
    """The same property with new internal names, URIs and units; data types stay."""
    if row.state != "mapped":
        return row
    tag = row.row_id.split("-")[-1][0]
    index = int(row.row_id[-5:])
    return replace(
        row,
        internal_name=token_name(seed, overlap_index, "v2", letter, tag, index),
        internal_uri=token_uri(seed, overlap_index, "v2", letter, tag, index, uri_root),
        internal_unit=token_name(seed, overlap_index, "v2", letter, tag, index, root="ro5u") if row.section == QUALITY else "",
        row_id=f"{letter}-v2-{tag}{index:05d}",
    )


# --------------------------------------------------------------------------
# Tables
# --------------------------------------------------------------------------

@dataclass
class ClassTable:
    cells: dict[RowKey, dict[CellKey, Cell]] = field(default_factory=dict)
    order: list[RowKey] = field(default_factory=list)
    names: dict[RowKey, str] = field(default_factory=dict)

    def flat(self) -> dict[tuple[str, str, str, int], Cell]:
        return {
            (section, uri, company, occurrence): cell
            for (section, uri), by_company in self.cells.items()
            for (company, occurrence), cell in by_company.items()
        }

    def keys(self) -> set[RowKey]:
        return set(self.cells)

    def absent_count(self) -> int:
        return sum(
            1 for by_company in self.cells.values() for cell in by_company.values()
            if cell and all(value == NA for value in cell)
        )

    def has_duplicate_rows(self) -> bool:
        return len(self.order) != len(set(self.order))

    def name_ties(self) -> int:
        counts: dict[tuple[str, str], int] = {}
        for (section, _uri), name in self.names.items():
            counts[(section, name)] = counts.get((section, name), 0) + 1
        return sum(1 for value in counts.values() if value > 1)


@dataclass(frozen=True)
class Member:
    """One (company, document version) a comparison is asked about."""

    company: str
    company_id: str
    document_id: str
    version_id: str
    label: str                  # "v1" | "v2"
    key: tuple[Any, ...] = ()   # (seed, overlap index, company, label)
    baseline_version_id: str = ""   # the company's v1 version id, for a v2 member


def occurrences(companies: Sequence[str]) -> list[CellKey]:
    seen: dict[str, int] = {}
    keys = []
    for name in companies:
        keys.append((name, seen.get(name, 0)))
        seen[name] = seen.get(name, 0) + 1
    return keys


def expected_table(documents: Sequence[DocumentPlan], class_uri: str) -> ClassTable:
    """The expected alignment of one class across the given document versions, from the plan alone."""
    table = ClassTable()
    keys = occurrences([document.company for document in documents])
    for kind in KINDS:
        for document in documents:
            for row in document.held(class_uri, kind):
                key = (kind, row.pca_uri)
                if key not in table.cells:
                    table.cells[key] = {}
                    table.order.append(key)
                    table.names[key] = row.pca_name
    for (kind, uri), by_company in table.cells.items():
        for document, cell_key in zip(documents, keys):
            row = document.row_for(class_uri, kind, uri)
            by_company[cell_key] = absent_cell(kind) if row is None else row.cell()
    return table


def _cell_from_values(kind: str, values: Sequence[Any]) -> Cell:
    return tuple("" if value is None else str(value) for value in values[: CELL_WIDTH[kind]])


def join_s1(
    members: Sequence[Member], data_by_member: Sequence[Mapping[str, Any]],
) -> ClassTable:
    """The evaluation-side join of the comparison data endpoints for one class (surface S1)."""
    table = ClassTable()
    keys = occurrences([member.company for member in members])
    per_company: list[dict[str, dict[RowKey, Mapping[str, Any]]]] = []
    for data in data_by_member:
        rows: dict[str, dict[RowKey, Mapping[str, Any]]] = {QUALITY: {}, ACTIVITY: {}}
        for item in data.get("qualities", []) or []:
            rows[QUALITY][(QUALITY, item["pca_uri"])] = item
        for item in data.get("activities", []) or []:
            rows[ACTIVITY][(ACTIVITY, item["pca_uri"])] = item
        per_company.append(rows)
    for kind in KINDS:
        for rows in per_company:
            for key, item in rows[kind].items():
                if key not in table.cells:
                    table.cells[key] = {}
                    table.order.append(key)
                    table.names[key] = str(item.get("pca_name", ""))
        for key in [item for item in table.order if item[0] == kind]:
            for cell_key, rows in zip(keys, per_company):
                item = rows[kind].get(key)
                if item is None:
                    table.cells[key][cell_key] = absent_cell(kind)
                elif item.get("internal_name") is None:
                    table.cells[key][cell_key] = blank_cell(kind)
                elif kind == QUALITY:
                    table.cells[key][cell_key] = _cell_from_values(kind, [
                        item.get("internal_name"), item.get("internal_uri"),
                        item.get("data_type"), item.get("internal_unit"),
                    ])
                else:
                    table.cells[key][cell_key] = _cell_from_values(kind, [
                        item.get("internal_name"), item.get("internal_uri"), item.get("return_type"),
                    ])
    return table


# --------------------------------------------------------------------------
# The CSV reader (surface S2)
# --------------------------------------------------------------------------

def parse_comparison_csv(text: str, class_by_label: Mapping[str, str]) -> dict[str, ClassTable]:
    """Read the server's CSV export into one table per class.

    Rows are padded to a common width, so a title row is one whose first cell
    is a title and whose other cells are empty. Company columns are read by
    position, so a company that appears twice keeps both groups.
    """
    rows = [list(row) for row in csv.reader(io.StringIO(text))]
    tables: dict[str, ClassTable] = {}
    current: ClassTable | None = None
    kind: str | None = None
    companies: list[CellKey] = []
    expecting_header = False

    def only_first(row: list[str]) -> bool:
        return bool(row) and bool(row[0]) and not any(row[1:])

    for row in rows:
        if not any(row):
            kind, expecting_header = None, False
            continue
        if only_first(row) and row[0].startswith("Class: "):
            label = row[0][len("Class: "):]
            uri = class_by_label.get(label, label)
            current = tables.setdefault(uri, ClassTable())
            kind, expecting_header = None, False
            continue
        if only_first(row) and row[0] in SECTION_TITLES.values() and current is not None:
            kind = QUALITY if row[0] == SECTION_TITLES[QUALITY] else ACTIVITY
            expecting_header = True
            continue
        if expecting_header and kind is not None:
            width = CELL_WIDTH[kind]
            headers = row[2:]
            names = [headers[index].rsplit(" - ", 1)[0] for index in range(0, len(headers), width) if headers[index]]
            companies = occurrences(names)
            expecting_header = False
            continue
        if kind is None or current is None:
            continue
        width = CELL_WIDTH[kind]
        key = (kind, row[1])
        current.cells.setdefault(key, {})
        current.order.append(key)
        current.names[key] = row[0]
        for index, cell_key in enumerate(companies):
            start = 2 + index * width
            current.cells[key][cell_key] = tuple(row[start:start + width])
    return tables


def class_labels(universe: Mapping[str, ClassUniverse]) -> dict[str, str]:
    return {info.class_label: uri for uri, info in universe.items()}


# --------------------------------------------------------------------------
# Comparing a result with the oracle
# --------------------------------------------------------------------------

def compare_tables(observed: ClassTable, expected: ClassTable) -> dict[str, Any]:
    """Key precision and recall, cell agreement and the one-sided gap counts for one class."""
    observed_keys, expected_keys = observed.keys(), expected.keys()
    matched = observed_keys & expected_keys
    flat_observed, flat_expected = observed.flat(), expected.flat()
    cell_mismatches = [key for key in flat_expected if flat_observed.get(key) != flat_expected[key]]
    expected_absent = {key for key, cell in flat_expected.items() if cell and all(value == NA for value in cell)}
    observed_absent = {key for key, cell in flat_observed.items() if cell and all(value == NA for value in cell)}
    mapped = {key for key, cell in flat_expected.items() if any(cell) and key not in expected_absent}
    blank = {key for key, cell in flat_expected.items() if cell and not any(cell)}
    return {
        "blank_expected": len(blank),
        "blank_matching": sum(1 for key in blank if flat_observed.get(key) == flat_expected[key]),
        "keys_expected": len(expected_keys), "keys_observed": len(observed_keys), "keys_matched": len(matched),
        "cells_expected": len(flat_expected), "cell_mismatches": len(cell_mismatches),
        "absent_expected": len(expected_absent), "absent_observed": len(observed_absent),
        "absent_true_positive": len(expected_absent & observed_absent),
        "absent_false_positive": len(observed_absent - expected_absent),
        "mapped_cells": len(mapped),
        "mapped_matching": sum(1 for key in mapped if flat_observed.get(key) == flat_expected[key]),
        "equal": not cell_mismatches and observed_keys == expected_keys
        and len(flat_observed) == len(flat_expected),
    }


def table_sha(table: ClassTable) -> str:
    payload = {"order": table.order, "cells": {"|".join(map(str, key)): cell for key, cell in sorted(table.flat().items())}}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, default=list).encode("utf-8")).hexdigest()


# --------------------------------------------------------------------------
# The edge-case fixture (section 10.8)
# --------------------------------------------------------------------------

EDGE_OVERLAP_INDEX = 9
NA_NAME = "N/A"


def edge_row(
    kind: str, term: Any | None, *, state: str, seed: int, letter: str, index: int, uri_root: str,
    units: Callable[[str], tuple[str, str]], name: str | None = None, custom: bool = False,
    type_value: str | None = None,
) -> RowPlan:
    tag = ("x" if kind == QUALITY else "y") if custom else ("q" if kind == QUALITY else "a")
    token = token_name(seed, EDGE_OVERLAP_INDEX, "v1", letter, tag, index)
    uri = token_uri(seed, EDGE_OVERLAP_INDEX, "v1", letter, tag, index, uri_root)
    default_type = (DATA_TYPES if kind == QUALITY else RETURN_TYPES)[0]
    uom, symbol = units(term.uri) if (kind == QUALITY and term is not None) else (("-", "") if kind == QUALITY else ("", ""))
    internal_name = token if name is None else name
    if state == "unmapped":
        internal_name, uri, type_value = "", "", ""
    elif state == "uri_only":
        internal_name, type_value = "", ""
    else:
        type_value = type_value or default_type
    return RowPlan(
        section=kind, pca_uri="" if custom else term.uri, pca_name="" if custom else term.label, state=state,
        internal_name=internal_name, internal_uri=uri,
        internal_unit=(token_name(seed, EDGE_OVERLAP_INDEX, "v1", letter, tag, index, root="ro5u")
                       if kind == QUALITY and state == "mapped" else ""),
        type_value=type_value or "", uom=uom, uom_symbol=symbol, custom=custom,
        row_id=f"{letter}-edge-{tag}{index:05d}",
    )


def edge_plans(
    universe: Mapping[str, ClassUniverse], units: Callable[[str], tuple[str, str]], *, seed: int,
    uri_root: str, special: str,
) -> dict[str, Any]:
    """Documents for the registered edge cases: one per company A, B and C, over a narrow and a wide class."""
    sized = sorted(universe.values(), key=lambda info: (len(info.qualities) + len(info.activities), info.class_uri))
    narrow, wide = sized[0], sized[-1]
    if len(wide.qualities) < 5 or not wide.activities:
        raise RuntimeError("the widest class does not license enough qualities for the edge-case fixture")
    qualities = keyed_order(wide.qualities, lambda term: term.uri, seed, "edge qualities")
    activity = keyed_order(wide.activities, lambda term: term.uri, seed, "edge activities")[0]
    narrow_quality = keyed_order(narrow.qualities or wide.qualities, lambda term: term.uri, seed, "edge narrow")[0]

    def row(kind: str, term: Any | None, letter: str, index: int, **kwargs: Any) -> RowPlan:
        return edge_row(kind, term, seed=seed, letter=letter, index=index, uri_root=uri_root, units=units, **kwargs)

    a_rows = {
        narrow.class_uri: {QUALITY: [row(QUALITY, narrow_quality, "A", 1, state="mapped")], ACTIVITY: []},
        wide.class_uri: {
            QUALITY: [
                row(QUALITY, qualities[0], "A", 2, state="mapped"),
                row(QUALITY, qualities[1], "A", 3, state="unmapped"),
                row(QUALITY, qualities[2], "A", 4, state="uri_only"),
                row(QUALITY, qualities[3], "A", 5, state="mapped", name=NA_NAME),
                row(QUALITY, qualities[4], "A", 6, state="mapped", name=special),
                row(QUALITY, None, "A", 7, state="mapped", custom=True),
                row(QUALITY, None, "A", 8, state="mapped", custom=True),
                row(QUALITY, None, "A", 9, state="unmapped", custom=True),
            ],
            ACTIVITY: [row(ACTIVITY, activity, "A", 10, state="mapped"), row(ACTIVITY, None, "A", 11, state="mapped", custom=True)],
        },
    }
    b_rows = {
        narrow.class_uri: {QUALITY: [row(QUALITY, narrow_quality, "B", 1, state="mapped")], ACTIVITY: []},
        wide.class_uri: {
            QUALITY: [row(QUALITY, qualities[0], "B", 2, state="mapped"), row(QUALITY, qualities[1], "B", 3, state="mapped"),
                      row(QUALITY, qualities[3], "B", 4, state="mapped")],
            ACTIVITY: [],
        },
    }
    c_rows = {
        narrow.class_uri: {QUALITY: [row(QUALITY, narrow_quality, "C", 1, state="mapped")], ACTIVITY: []},
        wide.class_uri: {QUALITY: [row(QUALITY, qualities[0], "C", 2, state="mapped")], ACTIVITY: []},
    }
    order = [narrow.class_uri, wide.class_uri]
    return {
        "narrow": narrow.class_uri, "wide": wide.class_uri,
        "companies": {
            "Company A": DocumentPlan(seed, EDGE_OVERLAP_INDEX, "Company A", "v1", order, a_rows),
            "Company B": DocumentPlan(seed, EDGE_OVERLAP_INDEX, "Company B", "v1", order, b_rows),
            "Company C": DocumentPlan(seed, EDGE_OVERLAP_INDEX, "Company C", "v1", order, c_rows),
        },
        "qualities": {
            "normal": qualities[0].uri, "unmapped": qualities[1].uri, "uri_only": qualities[2].uri,
            "na_name": qualities[3].uri, "special": qualities[4].uri,
        },
    }
