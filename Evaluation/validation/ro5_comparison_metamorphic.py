#!/usr/bin/env python3
"""RO5 comparison: alignment by PCA URI, metamorphic relations, surface agreement and edge cases.

The study builds its own fixtures. For each registered seed it installs that seed's
template (RO3's condition C1, so a clean document validates to ``pass``), and for
each overlap level and each of the five fixture companies it saves one document
that holds all 234 classes and then one follow-up version. A scenario is one class,
two to five companies and one overlap level: 37,440 in all. Each is evaluated on
two surfaces, the comparison data endpoints joined by this evaluation's own code
(S1) and the server's CSV export read back by its own parser (S2), against an
expected table computed from the generator's plan and never from the application.

The relations of plan section 10.6 are run on both surfaces, the two surfaces are
compared with each other, the thirteen edge cases of section 10.8 are observed,
and each relation is then run against ten seeded faults injected into the S1
reference comparator, so a zero count can be read as evidence.

Plan section 10.5 names this script ``ro5_comparison_metamorphic.py``; the sample of
follow-up scenarios, the determinism sample and the class-pair sample are registered
in ``config/ro5_relations.yaml``.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
REPO_ROOT = EVALUATION_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.clear_validation_graphs import clear_custom_graphs, custom_graphs
from validation.common import sharding
from validation.common.evidence import write_csv_evidence
from validation.common.graph_load import load_condition_graph
from validation.common.ro1 import build_registered_cases, load_population, parse_turtle
from validation.common.ro2 import licensed_properties_with_template
from validation.common.ro3 import _unit_for, combined_condition_graph
from validation.common.ro4_db import assert_empty_evaluation_database, connection, reset_ro4_documents
from validation.common.ro5 import (
    COMPANY_NAMES, OUTPUT_ROOT, Ro5ApiClient, company_directory, load_json_config, registered_seeds,
    require_ro5_environment, sha256_bytes, write_fixture_record, write_ro5,
)
from validation.common.ro5_log import Every, Progress, current, event, eta_text, run_logged
from validation.common.ro5_model import (
    ACTIVITY, COMPANIES, EDGE_OVERLAP_INDEX, KINDS, QUALITY, ClassTable, ClassUniverse, Member,
    build_fixture_plan, class_labels, edge_plans, parse_comparison_csv,
)
from validation.common.ro5_relations import Comparator, Ledger, S1Comparator, S2Comparator, non_diagnostic_relations
from validation.common.ro5_runner import (
    PlanBook, Scenario, aggregate_alignment, base_scenarios, compare_verdict, determinism_groups, evaluate_base_scenario,
    evaluate_determinism, prime_s2, s2_priming_plan,
    evaluate_follow_up, fault_counts, fault_scores, follow_up_sample, relation_table, stratified_sample,
)

STUDY = "ro5_comparison_metamorphic"
CORE = ("MR1", "MR2", "MR3", "MR4", "MR5", "MR6", "MR7", "MR8")
REGISTERED_SCENARIOS = 37_440
OBSERVATION_FIELDS = [
    "scenario", "seed", "overlap_index", "company_count", "class_uri", "rows_expected", "absent_expected",
    "s1_equal", "s2_equal", "surfaces_agree", "realised_jaccard", "feasible", "s1_absent_observed",
    "s2_absent_observed", "name_ties",
]


# --------------------------------------------------------------------------
# The property universe of a seed
# --------------------------------------------------------------------------

def universe_for_seed(seed_cases: Sequence[Any], oracle: Any, population: Any) -> dict[str, ClassUniverse]:
    """Each class's licensed set: its own template selections plus those of its named superclasses."""
    by_class = {case.class_uri: case for case in seed_cases}
    quality_terms = {term.uri: term for term in population.qualities}
    activity_terms = {term.uri: term for term in population.activities}
    universe: dict[str, ClassUniverse] = {}
    for case in seed_cases:
        qualities, activities = licensed_properties_with_template(oracle, population, case.class_uri, by_class)
        universe[case.class_uri] = ClassUniverse(
            class_uri=case.class_uri, class_label=case.class_label,
            qualities=tuple(sorted((quality_terms[uri] for uri in qualities), key=lambda term: term.uri)),
            activities=tuple(sorted((activity_terms[uri] for uri in activities), key=lambda term: term.uri)),
        )
    return universe


def make_units(oracle: Any) -> Callable[[str], tuple[str, str]]:
    cache: dict[str, tuple[str, str]] = {}

    def units(uri: str) -> tuple[str, str]:
        if uri not in cache:
            value = _unit_for(oracle, uri)
            cache[uri] = (value["uom"], value["uomSymbol"])
        return cache[uri]

    return units


# --------------------------------------------------------------------------
# Building the fixtures (the only part that needs GraphDB)
# --------------------------------------------------------------------------

def install_template(
    admin: Ro5ApiClient, seed: int, seed_cases: Sequence[Any], oracle: Any, batch_size: int,
) -> str:
    present = custom_graphs(admin)
    if present:
        raise RuntimeError(f"RO5 requires an empty custom-graph boundary; found {present}")
    generation = admin.generate(
        name=f"ro5-template-{seed}", mapped_classes=[case.as_api_mapping() for case in seed_cases]
    )
    turtle, _ = admin.download(str(generation["file_id"]))
    graph = combined_condition_graph(
        seed_cases, "C1", seed, template=parse_turtle(turtle), superclasses=oracle.transitive_superclasses,
    )
    name = f"urn:arrowmapper:validation:ro5:{seed}"
    load_condition_graph(admin, graph, name, batch_size=batch_size)
    return name


def _saved(outcome: Mapping[str, Any], what: str) -> Mapping[str, Any]:
    if outcome["status_code"] != 200 or not isinstance(outcome["body"], dict):
        body = json.dumps(outcome["body"], default=str)[:500]
        raise RuntimeError(f"RO5 could not save {what}: HTTP {outcome['status_code']} {body}")
    return outcome["body"]


def save_version(
    client: Ro5ApiClient, document_id: str, content: Mapping[str, Any], what: str,
) -> dict[str, Any]:
    started = time.monotonic()
    event(f"saving {what} through the validation gate")
    body = _saved(client.observe_save(document_id, content), what)
    event(f"saved {what} in {time.monotonic() - started:.0f}s")
    history_id = str(body["document_history_id"])
    fetched = client.observe_version(document_id, history_id)
    version = fetched["body"] if fetched["status_code"] == 200 and isinstance(fetched["body"], dict) else {}
    export = client.export_raw(document_id, history_id)
    return {
        "history_id": history_id, "version": str(body.get("version", "")),
        "ontology_version": version.get("ontology_version"),
        "previous_history_id": version.get("previous_history_id"), "author_name": version.get("author_name"),
        "validation_status": body.get("validation_status"),
        "export_sha256": sha256_bytes(export["bytes"]), "export_status": export["status_code"],
    }


def save_fixture(
    seed: int, overlap_index: int, overlap: float, universe: Mapping[str, ClassUniverse],
    units: Callable[[str], tuple[str, str]], config: Mapping[str, Any],
    clients: Mapping[str, Ro5ApiClient], directory: Mapping[str, Mapping[str, str]],
) -> tuple[Any, dict[str, Any]]:
    uri_root = config["canary"]["uri_root"]
    plan = build_fixture_plan(seed, overlap_index, overlap, universe, units, config, uri_root)
    documents: dict[str, Any] = {}
    for company in COMPANIES:
        client = clients[company]
        name = f"ro5-doc-{seed}-o{overlap_index}-{company[-1]}"
        created = client.create_document(name)
        document_id = str(created["document_id"])
        v1 = save_version(client, document_id, plan.v1[company].content_json(universe), f"{name} v1")
        documents[company] = {
            "company_id": directory[company]["company_id"], "user_id": directory[company]["user_id"],
            "document_id": document_id, "document_name": name, "v1": v1,
        }
    # Every company's follow-up is saved after every v1, so peer invariance has something to observe.
    for company in COMPANIES:
        content = plan.v2[company].content_json(universe)
        documents[company]["v2"] = save_version(clients[company], documents[company]["document_id"], content,
                                                f"{documents[company]['document_name']} v2")
    record = {
        "seed": seed, "overlap_index": overlap_index, "overlap": overlap, "company_order": plan.company_order,
        "documents": documents, "custom_classes": plan.custom_classes,
        "plan_fingerprints": {
            company: {"v1": plan.v1[company].fingerprint(), "v2": plan.v2[company].fingerprint()}
            for company in COMPANIES
        },
        "addition_infeasible": {
            company: sum(1 for row in plan.additions[company].values() if row is None) for company in COMPANIES
        },
    }
    return plan, record


def save_edge_fixture(
    plans: Mapping[str, Any], universe: Mapping[str, ClassUniverse], clients: Mapping[str, Ro5ApiClient],
    directory: Mapping[str, Mapping[str, str]], seed: int,
) -> dict[str, Any]:
    record: dict[str, Any] = {"seed": seed, "narrow": plans["narrow"], "wide": plans["wide"],
                              "qualities": plans["qualities"], "documents": {}}
    for company, plan in plans["companies"].items():
        client = clients[company]
        name = f"ro5-edge-{company[-1]}"
        document_id = str(client.create_document(name)["document_id"])
        outcome = client.observe_save(document_id, plan.content_json(universe))
        saved = outcome["status_code"] == 200 and isinstance(outcome["body"], dict)
        entry = {"company_id": directory[company]["company_id"], "document_id": document_id,
                 "save_status": outcome["status_code"]}
        if saved:
            entry["history_id"] = str(outcome["body"]["document_history_id"])
        record["documents"][company] = entry
    archived = clients["Company B"].archive_document(record["documents"]["Company B"]["document_id"])
    record["archive_status"] = archived["status_code"]
    return record


# --------------------------------------------------------------------------
# The live comparators
# --------------------------------------------------------------------------

class ClientPool:
    """One signed-in reader per worker thread; any standard user may read any version."""

    def __init__(self) -> None:
        self._local = threading.local()

    def client(self) -> Ro5ApiClient:
        client = getattr(self._local, "client", None)
        if client is None:
            client = Ro5ApiClient.from_environment()
            client.login_fixture_company("Company A", "user")
            self._local.client = client
        return client


class DataCache:
    def __init__(self, pool: ClientPool) -> None:
        self.pool = pool
        self.data: dict[tuple[str, str], Mapping[str, Any]] = {}
        self.calls = 0

    def fetch(self, version_id: str, class_uri: str) -> Mapping[str, Any]:
        key = (version_id, class_uri)
        if key not in self.data:
            outcome = self.pool.client().version_class_data(version_id, class_uri)
            self.calls += 1
            if outcome["status_code"] != 200 or not isinstance(outcome["body"], dict):
                raise RuntimeError(f"version-class-data failed for {key}: HTTP {outcome['status_code']}")
            self.data[key] = outcome["body"]
        return self.data[key]


def edge_ec08(wide: str, narrow: str, per_class_equal: Mapping[str, bool]) -> dict[str, Any]:
    """EC08 narrow and wide classes in the main run."""
    checked = {uri: per_class_equal.get(uri) for uri in (narrow, wide)}
    return {"id": "EC08", "name": "narrowest_and_widest_class", "expectation": "alignment_correct",
            "status": "observed",
            "holds": all(value is True for value in checked.values()) if all(v is not None for v in checked.values()) else None,
            "observed": {"classes_checked": checked}}


def edge_ec09(records: Mapping[Any, Mapping[str, Any]]) -> dict[str, Any]:
    """EC09 different ontology versions."""
    versions_seen = sorted({str(r["documents"][co][label].get("ontology_version"))
                            for r in records.values() for co in COMPANIES for label in ("v1", "v2")})
    return {"id": "EC09", "name": "different_ontology_versions", "expectation": "aligned_without_warning",
            "status": "not_observable" if len(versions_seen) < 2 else "observed",
            "holds": None if len(versions_seen) < 2 else True,
            "observed": {"distinct_ontology_versions": versions_seen}}


def edge_ec10(universe: Mapping[str, ClassUniverse], name_tie_variations: int, mr9_violations: int) -> dict[str, Any]:
    """EC10 equal PCA names."""
    ties = sum(
        1 for info in universe.values() for kind in KINDS
        if len({term.label for term in info.terms(kind)}) < len(info.terms(kind))
    )
    return {"id": "EC10", "name": "equal_pca_names", "expectation": "order_may_vary_content_equal",
            "status": "observed", "holds": mr9_violations == 0,
            "observed": {"classes_with_equal_names": ties, "order_variations_with_equal_content": name_tie_variations}}


def evaluate_edge_cases(
    pool: ClientPool, cache: DataCache, book: PlanBook, edge: Mapping[str, Any], plans: Mapping[str, Any],
    universe: Mapping[str, ClassUniverse], config: Mapping[str, Any], per_class_equal: Mapping[str, bool] | None,
    name_tie_variations: int, mr9_violations: int, *, defer_global: bool = False,
) -> list[dict[str, Any]]:
    """Observe the thirteen registered behaviours of plan section 10.8."""
    reader = pool.client()
    wide, narrow = edge["wide"], edge["narrow"]
    qualities = edge["qualities"]
    docs = edge["documents"]

    def member(company: str) -> Member:
        entry = docs[company]
        return Member(company, entry["company_id"], entry["document_id"], entry.get("history_id", ""), "v1")

    a, b, c = member("Company A"), member("Company B"), member("Company C")

    def csv_text(items: Sequence[Mapping[str, str]]) -> dict[str, Any]:
        return reader.comparison_export(list(items))

    def items_for(members: Sequence[Member], class_uri: str) -> list[dict[str, str]]:
        return [{"company_id": m.company_id, "document_id": m.document_id, "version_id": m.version_id,
                 "class_uri": class_uri} for m in members]

    labels = class_labels(universe)
    results: list[dict[str, Any]] = []

    def record(identifier: str, name: str, expectation: str, holds: bool | None, observed: Mapping[str, Any],
               status: str = "observed") -> None:
        results.append({"id": identifier, "name": name, "expectation": expectation, "status": status,
                        "holds": holds, "observed": dict(observed)})

    ab = csv_text(items_for([a, b], wide))
    ab_tables = parse_comparison_csv(ab["text"], labels)
    wide_table = ab_tables.get(wide, ClassTable())
    data_a = cache.fetch(a.version_id, wide)
    data_b = cache.fetch(b.version_id, wide)
    custom_tokens = {
        row.internal_name for row in plans["companies"]["Company A"].custom_rows(wide, QUALITY) if row.internal_name
    } | {row.internal_uri for row in plans["companies"]["Company A"].custom_rows(wide, QUALITY) if row.internal_uri}

    def cell(table: ClassTable, section: str, uri: str, company: str) -> tuple[str, ...] | None:
        return (table.cells.get((section, uri)) or {}).get((company, 0))

    # EC01 archived document
    versions = reader.class_versions(wide, b.company_id)
    listed = versions["status_code"] == 200 and any(
        item.get("version_id") == b.version_id for item in (versions["body"] or [])
    )
    companies_in_header = [name for (_s, _u), cells in wide_table.cells.items() for (name, _o) in cells]
    comparable = bool(data_b.get("found")) and "Company B" in companies_in_header
    record("EC01", "archived_document_in_comparison", "listed_and_comparable", listed and comparable,
           {"archive_status": edge.get("archive_status"), "listed": listed, "comparable": comparable})

    # EC02 and EC03 selected-but-unmapped
    unmapped_uri, uri_only_uri = qualities["unmapped"], qualities["uri_only"]
    rows_a = {item["pca_uri"]: item for item in data_a.get("qualities", [])}
    uri_text = json.dumps(data_a) + ab["text"]
    plan_a = plans["companies"]["Company A"]
    hidden_uri = next((row.internal_uri for row in plan_a.rows[wide][QUALITY] if row.state == "uri_only"), "")
    record("EC02", "row_with_uri_and_no_name", "unmapped_blank_uri_absent",
           rows_a.get(uri_only_uri, {}).get("internal_name") is None
           and rows_a.get(uri_only_uri, {}).get("internal_uri") is None
           and cell(wide_table, QUALITY, uri_only_uri, "Company A") == ("", "", "", "")
           and bool(hidden_uri) and hidden_uri not in uri_text,
           {"data_row": rows_a.get(uri_only_uri), "csv_cell": cell(wide_table, QUALITY, uri_only_uri, "Company A")})
    blank = cell(wide_table, QUALITY, unmapped_uri, "Company A")
    record("EC03", "selected_but_unmapped_row", "blank_in_csv_and_data_never_na",
           rows_a.get(unmapped_uri, {}).get("internal_name") is None and blank == ("", "", "", "")
           and cell(wide_table, QUALITY, unmapped_uri, "Company B") != ("N/A",) * 4,
           {"csv_cell": blank})

    # EC04 internal name N/A
    ac = csv_text(items_for([a, c], wide))
    ac_table = parse_comparison_csv(ac["text"], labels).get(wide, ClassTable())
    present = cell(ac_table, QUALITY, qualities["na_name"], "Company A")
    absent = cell(ac_table, QUALITY, qualities["na_name"], "Company C")
    record("EC04", "internal_name_na", "indistinguishable_from_sentinel_in_csv",
           bool(present and absent and present[0] == absent[0] == "N/A"),
           {"present_name_cell": present[0] if present else None, "absent_name_cell": absent[0] if absent else None})

    # EC05 and EC06 dropped items
    mismatched = items_for([a], wide) + [dict(items_for([b], wide)[0], company_id=c.company_id)]
    dropped = csv_text(mismatched)
    names = {n for cells in parse_comparison_csv(dropped["text"], labels).get(wide, ClassTable()).cells.values() for (n, _o) in cells}
    record("EC05", "mismatched_company_id", "dropped_with_200_and_no_column",
           dropped["status_code"] == 200 and names == {"Company A"},
           {"status": dropped["status_code"], "companies": sorted(names)})
    everything = csv_text([dict(items_for([a], wide)[0], company_id=b.company_id),
                           dict(items_for([b], wide)[0], company_id=a.company_id)])
    record("EC06", "every_item_dropped", "empty_body",
           everything["status_code"] == 200 and everything["text"] == "",
           {"status": everything["status_code"], "length": len(everything["text"])})

    # EC07 special characters
    special = config["special_characters"]
    csv_special = cell(wide_table, QUALITY, qualities["special"], "Company A")
    data_special = rows_a.get(qualities["special"], {}).get("internal_name")
    record("EC07", "special_characters", "preserved_verbatim",
           bool(csv_special) and csv_special[0] == special and data_special == special,
           {"csv": csv_special[0] if csv_special else None, "data": data_special})

    # EC08, EC09 and EC10 read what every seed produced, so a shard defers them to the merge.
    if defer_global:
        results.extend({"id": name, "status": "deferred"} for name in ("EC08", "EC09", "EC10"))
    else:
        results.extend([
            edge_ec08(wide, narrow, per_class_equal),
            edge_ec09(book.records),
            edge_ec10(universe, name_tie_variations, mr9_violations),
        ])

    # EC11, EC12 and EC13 custom rows
    export_a = reader.export_raw(docs["Company A"]["document_id"], docs["Company A"].get("history_id"))
    exported = json.loads(export_a["text"]) if export_a["status_code"] == 200 else {}
    entries = [
        item for section in exported.get("Ontologydata", []) if section.get("PCA_RDL_Class_URI") == wide
        for item in (section.get("Mapped_Data") or {}).get("Quality", []) if not item.get("pca_rdl_quality_uri")
    ]
    with_block = [item for item in entries if item.get("custom_mapped_data")]
    without_block = [item for item in entries if not item.get("custom_mapped_data")]
    record("EC11", "custom_row_without_internal_name", "no_custom_block_if_accepted",
           bool(without_block) and all(item.get("pca_rdl_quality_name") == "-" and item.get("data_type") is None
                                       for item in without_block),
           {"entries_without_block": len(without_block), "saved_status": docs["Company A"]["save_status"]})
    exported_text = export_a["text"]
    in_comparison = any(token in (json.dumps(data_a) + ab["text"]) for token in custom_tokens)
    in_export = all(exported_text.count(token) == 1 for token in custom_tokens)
    record("EC12", "custom_row_from_both_surfaces", "absent_from_comparison_present_in_export",
           bool(custom_tokens) and not in_comparison and in_export,
           {"custom_tokens": len(custom_tokens), "in_comparison": in_comparison, "in_export_once": in_export})
    block_names = [item["custom_mapped_data"]["company_mapping_quality_name"] for item in with_block]
    record("EC13", "two_custom_rows_in_one_class", "distinguishable_by_blocks_only",
           len(with_block) >= 2 and len(set(block_names)) == len(block_names)
           and all(item.get("pca_rdl_quality_name") == "-" for item in with_block),
           {"custom_entries": len(with_block), "distinct_blocks": len(set(block_names))})
    return results


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------

def parallel(items: Sequence[Any], worker: Callable[[Any], Any], workers: int, label: str) -> list[Any]:
    """Run ``worker`` over ``items`` on a thread pool, logging progress about once a minute."""
    results: list[Any] = [None] * len(items)
    # One line at every 100 items, and once a minute while the items are slow.
    progress = Progress(label, len(items))
    event(f"{label}: {len(items)} item(s) on {workers} worker(s)")

    def run(index: int) -> None:
        results[index] = worker(items[index])
        progress.step()

    with ThreadPoolExecutor(max_workers=workers) as executor:
        list(executor.map(run, range(len(items))))
    return results


def main() -> int:
    return run_logged("ro5_comparison_metamorphic", _main)


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed-limit", type=int, default=None)
    parser.add_argument("--overlap-limit", type=int, default=None)
    parser.add_argument("--class-limit", type=int, default=None)
    parser.add_argument("--follow-up-per-stratum", type=int, default=None)
    parser.add_argument("--workers", type=int, default=5)
    parser.add_argument(
        "--edge-fixture", action="store_true",
        help="in a divided run, this worker also builds and observes the edge-case fixture (the first seed's)",
    )
    sharding.add_arguments(parser)
    return parser.parse_args()


def _structure(
    seeds_all: Sequence[int], all_cases: Sequence[Any], oracle: Any, population: Any, units: Any,
    config: Mapping[str, Any], overlaps: Sequence[float],
) -> tuple[dict[int, dict[str, ClassUniverse]], dict[tuple[int, int], Any]]:
    """The universe and the fixture plan of every registered seed. Needs no stack."""
    universes: dict[int, dict[str, ClassUniverse]] = {}
    plans: dict[tuple[int, int], Any] = {}
    for seed in seeds_all:
        universes[seed] = universe_for_seed([case for case in all_cases if case.seed == seed], oracle, population)
        for overlap_index, overlap in enumerate(overlaps):
            plans[(seed, overlap_index)] = build_fixture_plan(
                seed, overlap_index, overlap, universes[seed], units, config, config["canary"]["uri_root"]
            )
    return universes, plans


def _adjacent(
    universes: Mapping[int, Mapping[str, ClassUniverse]], seeds_all: Sequence[int], sampling: Mapping[str, Any],
) -> tuple[dict[tuple[int, str], str], int]:
    """MR8's class pairs: adjacent classes at a fixed stride, so each seed contributes the registered number."""
    pair_every = max(1, len(universes[seeds_all[0]]) // int(sampling["class_additivity_pairs_per_cell"]))
    adjacent: dict[tuple[int, str], str] = {}
    for seed in universes:
        classes = list(universes[seed])
        for index in range(0, len(classes) - 1, pair_every):
            adjacent[(seed, classes[index])] = classes[index + 1]
    return adjacent, pair_every


def _prepare(args: argparse.Namespace) -> dict[str, Any]:
    config = load_json_config("ro5_relations.yaml")
    scenarios_config = config["scenarios"]
    overlaps = list(scenarios_config["overlap_levels"])[: args.overlap_limit or None]
    seeds_all = registered_seeds()
    population, source_oracle = load_population(REPO_ROOT)
    population.assert_registered_counts()
    all_cases = build_registered_cases(population, seeds_all)
    units = make_units(source_oracle)
    universes, plans = _structure(seeds_all, all_cases, source_oracle, population, units, config, overlaps)
    return {
        "config": config, "overlaps": overlaps, "counts": list(scenarios_config["company_counts"]),
        "per_stratum": args.follow_up_per_stratum or int(
            scenarios_config["follow_up"]["classes_sampled_per_stratum_company_and_overlap"]),
        "seeds_all": seeds_all, "population": population, "source_oracle": source_oracle,
        "all_cases": all_cases, "units": units, "universes": universes, "plans": plans,
    }


def _collect(args: argparse.Namespace, ctx: dict[str, Any]) -> dict[str, Any]:
    """Build the fixtures of the chosen seeds on this stack, then run every phase over them."""
    log = current()
    config, overlaps, counts = ctx["config"], ctx["overlaps"], ctx["counts"]
    seeds_all, per_stratum = ctx["seeds_all"], ctx["per_stratum"]
    sampling = config["sampling"]
    batch_size = int(os.environ.get("ARROWMAPPER_RO3_CONDITION_BATCH_SIZE", "500"))
    chosen = sharding.select(seeds_all, args.seed_indexes)
    if args.seed_limit:
        chosen = [(position, seed) for position, seed in chosen if position <= args.seed_limit]
    own = {seed for _, seed in chosen}
    log.stage("checking_environment")
    require_ro5_environment()
    directory = company_directory()
    admin = Ro5ApiClient.from_environment(); admin.login_fixture_admin()
    clients: dict[str, Ro5ApiClient] = {}
    for company in COMPANY_NAMES:
        clients[company] = Ro5ApiClient.from_environment()
        clients[company].login_fixture_company(company, "user")

    book = PlanBook()
    edge_record: dict[str, Any] = {}
    edge_plan: dict[str, Any] = {}
    first_universe: dict[str, ClassUniverse] = {}
    with connection() as conn:
        assert_empty_evaluation_database(conn)
    for order, (position, seed) in enumerate(chosen):
        log.stage("building_fixtures", seed=seed, seed_number=f"{position}/{len(seeds_all)}", overlaps=len(overlaps))
        seed_cases = [case for case in ctx["all_cases"] if case.seed == seed]
        universe = ctx["universes"][seed]
        event(f"installing the template graph of seed {seed}")
        install_template(admin, seed, seed_cases, ctx["source_oracle"], batch_size)
        try:
            for overlap_index, overlap in enumerate(overlaps):
                log.progress(overlap=overlap, overlap_number=f"{overlap_index + 1}/{len(overlaps)}")
                plan, record = save_fixture(
                    seed, overlap_index, overlap, universe, ctx["units"], config, clients, directory
                )
                for company in COMPANIES:
                    built = ctx["plans"][(seed, overlap_index)]
                    if plan.v1[company].fingerprint() != built.v1[company].fingerprint() \
                            or plan.v2[company].fingerprint() != built.v2[company].fingerprint():
                        raise RuntimeError(f"RO5 plan of {seed} overlap {overlap_index} is not reproducible")
                write_fixture_record(seed, overlap_index, record)
                book.add(plan, record, universe)
                event(f"fixture {seed} overlap {overlap}: 5 documents, 10 versions saved")
            wants_edge = order == 0 and (args.edge_fixture or not args.shard_out)
            if wants_edge:
                first_universe = universe
                event("building the edge-case fixture")
                edge_plan = edge_plans(universe, ctx["units"], seed=seed, uri_root=config["canary"]["uri_root"],
                                       special=config["special_characters"])
                edge_record = save_edge_fixture(edge_plan, universe, clients, directory, seed)
        finally:
            clear_custom_graphs(admin)

    pool = ClientPool()
    cache = DataCache(pool)
    s1 = S1Comparator(cache.fetch)
    class_by_label = {label: uri for seed in book.universes for label, uri in class_labels(book.universes[seed]).items()}

    def export(items: list[dict[str, str]]) -> Mapping[str, Any]:
        return pool.client().comparison_export(items)

    s2 = S2Comparator(export, class_by_label)

    # The samples are drawn over the whole registered design, then each worker keeps its own seeds' share.
    # The design needs plans and universes only, so every worker can reconstruct it without the other stacks.
    structural = PlanBook(plans=dict(ctx["plans"]), universes=dict(ctx["universes"]),
                          records={key: value for key, value in book.records.items()})
    scenarios_all = list(base_scenarios(structural, company_counts=counts, class_limit=args.class_limit))
    follow_all = list(follow_up_sample(structural, per_stratum=per_stratum, class_limit=args.class_limit))
    scenarios = [item for item in scenarios_all if item.seed in own]
    follow_items = [item for item in follow_all if item[0] in own]
    mr8_company_count = int(sampling["class_additivity_company_count"])
    adjacent, _pair_every = _adjacent(ctx["universes"], seeds_all, sampling)

    log.stage("priming_csv_surface", scenarios=len(scenarios), follow_ups=len(follow_items))
    priming = prime_s2(s2, s2_priming_plan(book, scenarios, follow_items), int(sampling["s2_classes_per_request"]),
                       lambda chunks, worker: parallel(chunks, worker, args.workers, "S2 batches"))
    event(f"S2 batches sent: {priming}")

    def work(scenario: Scenario):
        return evaluate_base_scenario(s1, s2, book, scenario, config, determinism=False,
                                      adjacent_class=adjacent.get((scenario.seed, scenario.class_uri))
                                      if scenario.company_count == mr8_company_count else None)

    log.stage("evaluating_scenarios", scenarios=len(scenarios))
    evaluated = parallel(scenarios, work, args.workers, "scenarios")
    by_seed: dict[int, dict[str, Any]] = {
        seed: {"rows": [], "per_surface": [], "base": Ledger(), "determinism": Ledger(), "follow": Ledger(),
               "follow_items": 0}
        for seed in own
    }
    for scenario, (row, scenario_ledger, results) in zip(scenarios, evaluated):
        entry = by_seed[scenario.seed]
        entry["rows"].append(row)
        entry["per_surface"].append(results)
        entry["base"].merge(scenario_ledger)

    log.stage("determinism_relation")
    groups = determinism_groups(book, scenarios, int(sampling["determinism_every"]))
    for group, item in zip(groups, parallel(groups, lambda group: evaluate_determinism([s1, s2], group), args.workers, "determinism")):
        by_seed[group[0][0].key[0]]["determinism"].merge(item)
    log.stage("follow_up_relations", follow_ups=len(follow_items))
    follow_ledgers = parallel(follow_items, lambda item: evaluate_follow_up([s1, s2], book, item), args.workers, "follow-ups")
    for item, follow_ledger in zip(follow_items, follow_ledgers):
        by_seed[item[0]]["follow"].merge(follow_ledger)
        by_seed[item[0]]["follow_items"] += 1

    log.stage("seeded_fault_sensitivity")
    sample = [item for item in stratified_sample(scenarios_all, int(sampling["fault_sensitivity_scenarios"])) if item.seed in own]
    follow_sample = [
        item for item in stratified_sample(follow_all, int(sampling["fault_sensitivity_follow_ups"])) if item[0] in own
    ]
    adjacent_by_class = {class_uri: other for (_seed, class_uri), other in adjacent.items()}
    kills, tests = fault_counts(cache.fetch, book, config, sample, follow_sample, adjacent_by_class)

    edge_results: list[dict[str, Any]] = []
    if edge_record:
        log.stage("edge_cases")
        edge_results = evaluate_edge_cases(
            pool, cache, book, edge_record, edge_plan, first_universe, config, None, 0, 0, defer_global=True,
        )
    return {
        "seeds": sorted(own),
        "by_seed": {
            str(seed): {key: (value.to_dict() if isinstance(value, Ledger) else value) for key, value in entry.items()}
            for seed, entry in by_seed.items()
        },
        "kills": kills, "tests": tests,
        "records": {f"{seed}-o{overlap}": record for (seed, overlap), record in book.records.items()},
        "edge_results": edge_results, "edge": {"wide": edge_record.get("wide"), "narrow": edge_record.get("narrow")},
        "requests": {"s1_data_requests": cache.calls, "s2_export_requests": s2.requests, "s2_priming_batches": priming},
    }


def _finish(
    args: argparse.Namespace, ctx: dict[str, Any], seeds_run: Sequence[int], by_seed: Mapping[int, Mapping[str, Any]],
    kills: Mapping[str, Mapping[str, int]], tests: Mapping[str, Mapping[str, int]],
    records: Mapping[tuple[int, int], Mapping[str, Any]], edge_results: list[dict[str, Any]],
    edge: Mapping[str, Any], requests: Mapping[str, int],
) -> int:
    """Everything after the requests, shared by an undivided run and a merge of shards."""
    log = current()
    config, seeds_all = ctx["config"], ctx["seeds_all"]
    sampling = config["sampling"]
    order = [seed for seed in seeds_all if seed in by_seed]
    rows = [row for seed in order for row in by_seed[seed]["rows"]]
    per_surface = [item for seed in order for item in by_seed[seed]["per_surface"]]
    ledger = Ledger()
    for part in ("base", "determinism", "follow"):
        for seed in order:
            ledger.merge(by_seed[seed][part])
    follow_up_scenarios = sum(by_seed[seed]["follow_items"] for seed in order)
    sensitivity = fault_scores(kills, tests, config)

    first_seed = order[0] if order else None
    if edge_results and first_seed is not None:
        per_class_equal: dict[str, bool] = {}
        for row in rows:
            per_class_equal[row["class_uri"]] = per_class_equal.get(row["class_uri"], True) and bool(row["s1_equal"] and row["s2_equal"])
        finals = {
            "EC08": edge_ec08(edge["wide"], edge["narrow"], per_class_equal),
            "EC09": edge_ec09(records),
            "EC10": edge_ec10(ctx["universes"][first_seed], ledger.name_tie_variations, ledger.violation_count("MR9")),
        }
        edge_results = [finals.get(item["id"], item) if item.get("status") == "deferred" else item for item in edge_results]

    log.stage("writing_evidence")
    shortened = bool(
        args.seed_limit or args.overlap_limit or args.class_limit or args.follow_up_per_stratum
        or not sharding.is_complete(list(seeds_run), seeds_all)
    )
    book_like = PlanBook(records=dict(records))
    cache_like = type("Calls", (), {"calls": requests["s1_data_requests"]})()
    metrics = summarise(rows, per_surface, ledger, sensitivity, edge_results, book_like, config, shortened,
                        follow_up_scenarios, cache_like)
    metrics["requests"] = dict(requests)
    mr8_company_count = int(sampling["class_additivity_company_count"])
    adjacent, pair_every = _adjacent(ctx["universes"], seeds_all, sampling)
    metrics["sampling"] = {
        "mr8": {"company_count": mr8_company_count, "class_pairs_per_seed": len(adjacent) // max(1, len(ctx["universes"])),
                "stride": pair_every, "tests_s1": ledger.test_count("MR8", "S1"), "tests_s2": ledger.test_count("MR8", "S2")},
        "mr9": {"every": int(sampling["determinism_every"]), "tests_s1": ledger.test_count("MR9", "S1"),
                "tests_s2": ledger.test_count("MR9", "S2")},
        "follow_up_classes_per_stratum": ctx["per_stratum"],
        "s2_classes_per_request": int(sampling["s2_classes_per_request"]),
    }
    verdict = compare_verdict(metrics)
    limitations = [
        "Generated company mappings over the pinned PCA RDL and seeded templates, not real company data.",
        "The browser join of the comparison screen (buildProperties) is not checked: S1 is this evaluation's own join over the data endpoints and S2 is the server's CSV, so the alignment the screen shows has no evidence (decision D9, a registered known exclusion).",
        "A successful comparison shows a technical precondition for interoperability, not interoperability.",
        f"MR8 ran on {metrics['sampling']['mr8']['tests_s1']} adjacent class pairs of {mr8_company_count}-company scenarios, MR9 on every "
        f"{metrics['sampling']['mr9']['every']}th class, and the follow-up relations on {ctx['per_stratum']} classes per stratum, company and overlap; "
        "none ran on the whole population.",
        "MR2 observes whether the order a document is saved in changes a comparison table. The data endpoint reads the normalised tables without an order, so a seeded comparator fault cannot depend on that order and MR2 kills none of them; it is not required to.",
    ]
    if shortened:
        limitations.append("Shortened run: the registered scale was reduced, so the verdict stays pending.")
    write_csv_evidence(OUTPUT_ROOT / "observations.csv", OBSERVATION_FIELDS, rows)
    write_ro5("comparison_metamorphic.json", {"relations": relation_table(ledger, list(CORE) + ["MR9"], ["S1", "S2"]),
              "violations": ledger.violations[:200], "edge_cases": edge_results, "sensitivity": sensitivity},
              metrics, verdict, limitations)
    event(f"comparison: {len(rows)} scenarios, {metrics['core_relation_violations']} relation violations, verdict {verdict}")
    return 1 if verdict == "not_supported" else 0


def _from_payload(payload: Mapping[str, Any]) -> dict[int, dict[str, Any]]:
    result: dict[int, dict[str, Any]] = {}
    for seed, entry in payload["by_seed"].items():
        result[int(seed)] = {
            "rows": entry["rows"], "per_surface": entry["per_surface"], "follow_items": entry["follow_items"],
            **{part: Ledger.from_dict(entry[part]) for part in ("base", "determinism", "follow")},
        }
    return result


def _main() -> int:
    args = _arguments()
    ctx = _prepare(args)
    if args.merge_from:
        shards = sharding.read_shards(args.merge_from, STUDY)
        sharding.merged_seeds(shards)
        by_seed: dict[int, dict[str, Any]] = {}
        kills: dict[str, dict[str, int]] = {}
        tests: dict[str, dict[str, int]] = {}
        records: dict[tuple[int, int], Mapping[str, Any]] = {}
        requests: Counter = Counter()
        edge_results: list[dict[str, Any]] = []
        edge: Mapping[str, Any] = {}
        for shard in shards:
            data = shard["data"]
            by_seed.update(_from_payload(data))
            for fault, relations in data["kills"].items():
                target = kills.setdefault(fault, {})
                for relation, count in relations.items():
                    target[relation] = target.get(relation, 0) + count
            for fault, relations in data["tests"].items():
                target = tests.setdefault(fault, {})
                for relation, count in relations.items():
                    target[relation] = target.get(relation, 0) + count
            for key, record in data["records"].items():
                seed, overlap = key.split("-o")
                records[(int(seed), int(overlap))] = record
            requests.update(data["requests"])
            if data["edge_results"]:
                edge_results, edge = data["edge_results"], data["edge"]
        event("merging shards", shards=len(shards), seeds=len(by_seed))
        return _finish(args, ctx, sorted(by_seed), by_seed, kills, tests, records, edge_results, edge, dict(requests))

    collected = _collect(args, ctx)
    if args.shard_out:
        sharding.write_shard(args.shard_out, STUDY, collected, seeds=collected["seeds"])
        event("shard written", seeds=len(collected["seeds"]), directory=args.shard_out)
        return 0
    records = {tuple(map(int, key.split("-o"))): record for key, record in collected["records"].items()}
    return _finish(args, ctx, collected["seeds"], _from_payload(collected), collected["kills"], collected["tests"],
                   records, collected["edge_results"], collected["edge"], collected["requests"])


def summarise(
    rows: list[dict[str, Any]], per_surface: list[dict[str, Any]], ledger: Ledger, sensitivity: Mapping[str, Any],
    edge_results: list[dict[str, Any]], book: PlanBook, config: Mapping[str, Any], shortened: bool,
    follow_up_scenarios: int, cache: DataCache,
) -> dict[str, Any]:
    surfaces = {name: aggregate_alignment(per_surface, name) for name in ("S1", "S2")}
    core_violations = sum(ledger.violation_count(relation) for relation in CORE)
    agree = sum(1 for row in rows if row["surfaces_agree"])
    by_cell: dict[str, Counter] = defaultdict(Counter)
    for row, results in zip(rows, per_surface):
        key = f"N{row['company_count']}-o{row['overlap_index']}"
        by_cell[key]["scenarios"] += 1
        by_cell[key]["absent_expected"] += results["S1"]["absent_expected"]
        by_cell[key]["absent_correct_s1"] += results["S1"]["absent_true_positive"]
        by_cell[key]["absent_correct_s2"] += results["S2"]["absent_true_positive"]
    overlap_levels: dict[str, dict[str, Any]] = {}
    for row in rows:
        level = overlap_levels.setdefault(str(row["overlap_index"]), {"jaccard": [], "feasible": 0, "infeasible": 0})
        if row["realised_jaccard"] != "":
            level["jaccard"].append(float(row["realised_jaccard"]))
        level["feasible" if row["feasible"] else "infeasible"] += 1
    realised = {
        key: {"mean_jaccard": (sum(v["jaccard"]) / len(v["jaccard"])) if v["jaccard"] else None,
              "feasible_scenarios": v["feasible"], "infeasible_scenarios": v["infeasible"]}
        for key, v in sorted(overlap_levels.items())
    }
    scores = sensitivity["scores"]
    invariance_only = list(config["relations"].get("invariance_only", []))
    non_diagnostic = non_diagnostic_relations(scores["per_relation"], invariance_only)
    return {
        "scenarios": len(rows), "registered_scenarios": REGISTERED_SCENARIOS, "shortened": shortened,
        "surfaces": surfaces,
        "surface_agreement": {"scenarios": len(rows), "agree": agree, "rate": agree / len(rows) if rows else None},
        "core_relation_violations": core_violations,
        "relation_tests": {f"{r}:{s}": ledger.test_count(r, s) for r in list(CORE) + ["MR9"] for s in ("S1", "S2")},
        "relation_violations": {f"{r}:{s}": ledger.violation_count(r, s) for r in list(CORE) + ["MR9"] for s in ("S1", "S2")},
        "mr9_name_tie_order_variations": ledger.name_tie_variations,
        "follow_up_scenarios": follow_up_scenarios,
        "follow_up_samples": dict(ledger.samples),
        "gap_by_company_count_and_overlap": {key: dict(value) for key, value in sorted(by_cell.items())},
        "realised_overlap": realised,
        "infeasible_scenarios": sum(1 for row in rows if not row["feasible"]),
        "sensitivity_mutation_score": scores["suite_mutation_score"],
        "sensitivity_per_relation": {name: {"mutation_score": item["mutation_score"], "killed": item["killed"],
                                            "diagnostic": item["diagnostic"]} for name, item in scores["per_relation"].items()},
        "non_diagnostic_relations": non_diagnostic,
        "invariance_only_relations": invariance_only,
        "equivalent_faults": scores["mutants_equivalent"],
        "reference_fault_violations": sensitivity["reference_violations"],
        "edge_cases": [{k: v for k, v in item.items() if k != "observed"} for item in edge_results],
        "edge_expectation_failures": [item["id"] for item in edge_results if item["status"] == "observed" and item["holds"] is False],
        "edge_cases_not_observable": [item["id"] for item in edge_results if item["status"] == "not_observable"],
        "browser_check": {"performed": False, "reason": "registered known exclusion (decision D9): the screen's own join is not checked"},
        "version_data_calls": cache.calls,
        "distinct_ontology_versions": sorted({str(r["documents"][c][v].get("ontology_version"))
                                              for r in book.records.values() for c in COMPANIES for v in ("v1", "v2")}),
    }


if __name__ == "__main__":
    raise SystemExit(main())
