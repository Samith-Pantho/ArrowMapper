#!/usr/bin/env python3
"""RO5 export contract: required fields, unknown fields and the export relations.

Every saved document version of the comparison fixture is exported through the
public ``GET /api/v1/documents/{id}/export`` endpoint. Each response is checked
against ``config/ro5_export_contract.yaml``, which lists in advance every path an
export may contain: a required path must be present with the saved value, a path
that the contract does not list is an unknown field, and the declared disclosures
(a custom row's own block, and ``Metadata.created_by``) must be where the contract
puts them.

The six export relations of plan section 10.6 are then run over the pairs of
versions and over repeated requests. The raw responses are kept under
``artifacts/exports/`` with an index and an oracle file, which the privacy search
and the independent consumer read, so those two studies need no database.

This is the last study that needs the application, so it clears the documents it
read before it finishes.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any, Mapping

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
REPO_ROOT = EVALUATION_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common import sharding
from validation.common.ro1 import build_registered_cases, load_population
from validation.common.ro4_db import connection, reset_ro4_documents
from validation.common.ro5 import (
    EXPORT_DIRECTORY, Ro5ApiClient, company_directory, load_fixture_records, load_json_config,
    registered_seeds, require_ro5_environment, sha256_bytes, write_ro5,
)
from validation.common.ro5_log import Progress, current, event, eta_text, run_logged
from validation.common.ro5_model import ACTIVITY, COMPANIES, KINDS, QUALITY, build_fixture_plan
from validation.common.ro5_privacy import check_required, export_expectation, unknown_paths
from validation.common.ro5_relations import Ledger
from validation.ro5_comparison_metamorphic import make_units, universe_for_seed

SECTION_KEYS = {QUALITY: ("Quality", "pca_rdl_quality_uri"), ACTIVITY: ("Potential", "pca_rdl_function_uri")}
EXPORT_FIELD = {"EX1": "rename_invariance", "EX2": "peer_invariance", "EX3": "determinism",
                "EX4": "addressing_equivalence", "EX5": "re_save_idempotence", "EX6": "custom_row_disclosure"}


# --------------------------------------------------------------------------
# Reading an export
# --------------------------------------------------------------------------

def class_entry(export: Mapping[str, Any], class_uri: str) -> Mapping[str, Any]:
    for item in export.get("Ontologydata", []) or []:
        if item.get("PCA_RDL_Class_URI") == class_uri:
            return item
    return {}


def linked_entries(export: Mapping[str, Any], class_uri: str) -> dict[tuple[str, str], Mapping[str, Any]]:
    """PCA-linked rows of one class, keyed by section and PCA URI."""
    result: dict[tuple[str, str], Mapping[str, Any]] = {}
    mapped = class_entry(export, class_uri).get("Mapped_Data") or {}
    for kind, (key, uri_key) in SECTION_KEYS.items():
        for entry in mapped.get(key, []) or []:
            if entry.get(uri_key):
                result[(kind, entry[uri_key])] = entry
    return result


def custom_blocks(export: Mapping[str, Any], class_uri: str) -> dict[str, Mapping[str, Any]]:
    """Custom rows of one class, keyed by the company's own name inside the block."""
    result: dict[str, Mapping[str, Any]] = {}
    mapped = class_entry(export, class_uri).get("Mapped_Data") or {}
    for kind, (key, uri_key) in SECTION_KEYS.items():
        prefix = "quality" if kind == QUALITY else "potential"
        for entry in mapped.get(key, []) or []:
            block = entry.get("custom_mapped_data")
            if not entry.get(uri_key) and block:
                result[str(block.get(f"company_mapping_{prefix}_name"))] = entry
    return result


def custom_on_linked_rows(export: Mapping[str, Any]) -> int:
    count = 0
    for item in export.get("Ontologydata", []) or []:
        mapped = item.get("Mapped_Data") or {}
        for kind, (key, uri_key) in SECTION_KEYS.items():
            count += sum(1 for entry in mapped.get(key, []) or [] if entry.get(uri_key) and "custom_mapped_data" in entry)
    return count


# --------------------------------------------------------------------------
# The export relations
# --------------------------------------------------------------------------

def check_ex1(
    v1: Mapping[str, Any], v2: Mapping[str, Any], rename_classes: list[str], ledger: Ledger, scenario: str,
) -> None:
    """Internal names, URIs and units changed: the exported PCA-linked rows do not."""
    for class_uri in rename_classes:
        ledger.check("EX1", "export", f"{scenario}:{class_uri}",
                     linked_entries(v1, class_uri) == linked_entries(v2, class_uri),
                     "a PCA-linked row changed when only internal values were renamed")


def check_ex5(
    v1: Mapping[str, Any], v2: Mapping[str, Any], unchanged_classes: list[str], ledger: Ledger, scenario: str,
) -> None:
    """The same content saved again: the class content is unchanged, and the version fields differ."""
    for class_uri in unchanged_classes:
        same = (linked_entries(v1, class_uri) == linked_entries(v2, class_uri)
                and custom_blocks(v1, class_uri) == custom_blocks(v2, class_uri))
        ledger.check("EX5", "export", f"{scenario}:{class_uri}", same, "the re-saved class content differs")
    differs = (
        v1.get("Version") != v2.get("Version")
        and (v1.get("Metadata") or {}).get("previous_version") != (v2.get("Metadata") or {}).get("previous_version")
    )
    ledger.check("EX5", "export", f"{scenario}:versions", differs, "Version and previous_version did not advance")


def check_ex6(
    v1_text: str, v2: Mapping[str, Any], v2_text: str, rename_custom: list[tuple[str, list[Any], list[Any]]],
    ledger: Ledger, scenario: str,
) -> None:
    """One custom row renamed: exactly its block changes, to the new values."""
    for class_uri, old_rows, new_rows in rename_custom:
        blocks = custom_blocks(v2, class_uri)
        new_names = {row.internal_name for row in new_rows}
        correct = set(blocks) == new_names and all(
            blocks[row.internal_name]["custom_mapped_data"].get(
                f"company_mapping_{'quality' if row.section == QUALITY else 'potential'}_uri") == row.internal_uri
            for row in new_rows if row.internal_name in blocks
        )
        gone = all(row.internal_name not in v2_text and row.internal_uri not in v2_text for row in old_rows)
        ledger.check("EX6", "export", f"{scenario}:{class_uri}", correct and gone,
                     "a custom block did not change to the new values, or the old values remain")


# --------------------------------------------------------------------------
# One company's pair of versions
# --------------------------------------------------------------------------

def export_company(
    client: Any, plan: Any, record: Mapping[str, Any], company: str, universe: Mapping[str, Any],
    directory: Mapping[str, Mapping[str, str]], ledger: Ledger, export_dir: Path, seed: int, overlap_index: int,
    contract: Mapping[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    document = record["documents"][company]
    listing = client.observe_versions(document["document_id"])
    versions = {item["document_history_id"]: item for item in (listing["body"] or {}).get("versions", [])}
    rows: list[dict[str, Any]] = []
    index_entries: list[dict[str, Any]] = []
    oracle: dict[str, Any] = {}
    exports: dict[str, tuple[Mapping[str, Any], str]] = {}
    letter = company[-1]

    for label in ("v1", "v2"):
        saved = document[label]
        history_id = saved["history_id"]
        scenario = f"{seed}-o{overlap_index}-{letter}-{label}"
        first = client.export_raw(document["document_id"], history_id)
        second = client.export_raw(document["document_id"], history_id)
        by_number = client.export_raw(document["document_id"], saved["version"])
        ledger.check("EX3", "export", scenario, first["bytes"] == second["bytes"] and first["status_code"] == 200,
                     "the same export requested twice differs")
        addressing = [by_number["bytes"] == first["bytes"]]
        if label == "v2":
            default = client.export_raw(document["document_id"])
            addressing.append(default["bytes"] == first["bytes"])
        ledger.check("EX4", "export", scenario, all(addressing) and by_number["status_code"] == 200,
                     "the version addressed by number or by default differs from the one addressed by identifier")
        ledger.check("EX2", "export", scenario, sha256_bytes(first["bytes"]) == saved["export_sha256"],
                     "the export changed after other companies saved new versions")
        text = first["text"]
        export = json.loads(text) if first["status_code"] == 200 else {}
        exports[label] = (export, text)

        previous = versions.get(saved.get("previous_history_id") or "", {}).get("version")
        expectation = export_expectation(
            plan.document(company, label), universe, title=document["document_name"], version=saved["version"],
            created_by=directory[company]["full_name"] or directory[company]["email"],
            previous_version=previous, ontology_version=saved.get("ontology_version"),
        )
        required = check_required(export, expectation)
        unknown = unknown_paths(export, contract)
        misplaced = custom_on_linked_rows(export)
        file_name = f"{seed}-o{overlap_index}-{letter}-{label}.json"
        (export_dir / file_name).write_bytes(first["bytes"])
        rows.append({
            "export": file_name, "status": first["status_code"], "bytes": len(first["bytes"]),
            "sha256": sha256_bytes(first["bytes"]), "required_expected": required["expected"],
            "required_matched": required["matched"], "unknown_paths": unknown, "custom_block_on_linked_row": misplaced,
            "misses": required["misses"][:5],
        })
        customs = sorted(
            token for by_kind in plan.document(company, label).rows.values() for kind_rows in by_kind.values()
            for row in kind_rows if row.custom and row.state == "mapped" for token in (row.internal_name, row.internal_uri)
        )
        index_entries.append({
            "file": file_name, "seed": seed, "overlap_index": overlap_index, "owner": company, "letter": letter,
            "label": label, "document_id": document["document_id"], "history_id": history_id,
            "author": directory[company]["full_name"] or directory[company]["email"], "custom_tokens": customs,
        })
        doc_plan = plan.document(company, label)
        oracle[file_name] = {
            "classes": sorted(doc_plan.section_order),
            "quality_uris": {uri: sorted(r.pca_uri for r in doc_plan.held(uri, QUALITY)) for uri in doc_plan.section_order},
            "activity_uris": {uri: sorted(r.pca_uri for r in doc_plan.held(uri, ACTIVITY)) for uri in doc_plan.section_order},
            "data_types": {
                f"{uri}|{r.pca_uri}": (r.type_value if r.state == "mapped" else None)
                for uri in doc_plan.section_order for r in doc_plan.held(uri, QUALITY)
            },
            "version": saved["version"], "ontology_version": saved.get("ontology_version"),
        }

    (v1, v1_text), (v2, v2_text) = exports["v1"], exports["v2"]
    strata = plan.strata[company]
    rename = [uri for uri, stratum in strata.items() if stratum == "rename"]
    unchanged = [uri for uri, stratum in strata.items() if stratum == "unchanged"]
    scenario = f"{seed}-o{overlap_index}-{letter}"
    check_ex1(v1, v2, rename, ledger, scenario)
    check_ex5(v1, v2, unchanged, ledger, scenario)
    rename_custom = []
    for uri in rename:
        old = [row for kind in KINDS for row in plan.v1[company].custom_rows(uri, kind) if row.state == "mapped"]
        new = [row for kind in KINDS for row in plan.v2[company].custom_rows(uri, kind) if row.state == "mapped"]
        if old:
            rename_custom.append((uri, old, new))
    check_ex6(v1_text, v2, v2_text, rename_custom, ledger, scenario)
    return rows, index_entries, oracle


def summarise(rows: list[dict[str, Any]], ledger: Ledger, shortened: bool) -> tuple[dict[str, Any], str]:
    expected = sum(row["required_expected"] for row in rows)
    matched = sum(row["required_matched"] for row in rows)
    unknown = sum(len(row["unknown_paths"]) for row in rows)
    unreadable = sum(row["status"] != 200 for row in rows)
    relations = {
        name: {"tests": ledger.test_count(name), "violations": ledger.violation_count(name)} for name in EXPORT_FIELD
    }
    determinism = (
        1 - ledger.violation_count("EX3") / ledger.test_count("EX3") if ledger.test_count("EX3") else None
    )
    metrics = {
        "exports": len(rows), "export_status_failures": unreadable, "shortened": shortened,
        "required_fields_expected": expected, "required_fields_matched": matched,
        "required_field_recall": matched / expected if expected else None,
        "unknown_field_count": unknown,
        "unknown_paths": sorted({path for row in rows for path in row["unknown_paths"]})[:20],
        "custom_blocks_on_linked_rows": sum(row["custom_block_on_linked_row"] for row in rows),
        "deterministic_export_agreement": determinism, "relations": relations,
        "relation_violations": sum(item["violations"] for name, item in relations.items() if name != "EX6"),
        "ex6_violations": relations["EX6"]["violations"],
        "violation_examples": ledger.violations[:10],
    }
    failed = (
        unreadable or unknown or metrics["custom_blocks_on_linked_rows"] or metrics["relation_violations"]
        or (metrics["required_field_recall"] is not None and metrics["required_field_recall"] < 1.0)
        or (determinism is not None and determinism < 1.0)
    )
    if failed:
        return metrics, "not_supported"
    if shortened or not rows:
        return metrics, "pending"
    return metrics, "supported"


def main() -> int:
    return run_logged("ro5_export_contract", _main)


STUDY = "ro5_export_contract"


def _main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep-database", action="store_true", help="leave the saved documents in place")
    sharding.add_arguments(parser)
    args = parser.parse_args()
    log = current()
    if args.merge_from:
        return _merge(args, log)
    log.stage("checking_environment")
    require_ro5_environment()  # before the try: a refused environment must never reach the cleanup below
    try:
        return _study(args, log)
    finally:
        # The documents are cleared even when the study stops early, so the next run's
        # empty-database check does not trip over what this one left behind.
        if not args.keep_database:
            log.stage("clearing_documents")
            try:
                with connection() as conn:
                    reset_ro4_documents(conn)
            except Exception as error:  # a failed cleanup must not hide the study's own result
                event(f"could not clear the evaluation documents: {type(error).__name__}: {error}")


def _study(args: argparse.Namespace, log: Any) -> int:
    config = load_json_config("ro5_relations.yaml")
    contract = load_json_config("ro5_export_contract.yaml")
    records = load_fixture_records()
    registered = registered_seeds()
    chosen = {seed for _, seed in sharding.select(registered, args.seed_indexes)}
    mine = [record for record in records if record["seed"] in chosen]
    log.stage("loading_population", fixtures=len(mine))
    population, source_oracle = load_population(REPO_ROOT)
    population.assert_registered_counts()
    # Cases are numbered by a seed's place in the registered list, so they are built over all of it.
    cases = build_registered_cases(population, registered)
    units = make_units(source_oracle)
    directory = company_directory()
    clients = {}
    for company in COMPANIES:
        clients[company] = Ro5ApiClient.from_environment()
        clients[company].login_fixture_company(company, "user")

    EXPORT_DIRECTORY.mkdir(parents=True, exist_ok=True)
    per_seed: dict[int, dict[str, Any]] = {}
    universes: dict[int, dict[str, Any]] = {}
    started = time.monotonic()
    exported = Progress("exports checked", len(mine) * len(COMPANIES) * 2)
    for position, record in enumerate(mine, 1):
        seed, overlap_index = record["seed"], record["overlap_index"]
        log.stage("exporting_versions", seed=seed, overlap_index=overlap_index, fixture=f"{position}/{len(mine)}")
        if seed not in universes:
            universes[seed] = universe_for_seed([case for case in cases if case.seed == seed], source_oracle, population)
        plan = build_fixture_plan(seed, overlap_index, record["overlap"], universes[seed], units, config,
                                  config["canary"]["uri_root"])
        entry = per_seed.setdefault(seed, {"rows": [], "index": [], "oracle": {}, "ledger": Ledger()})
        for company in COMPANIES:
            expected = record["plan_fingerprints"][company]
            if plan.v1[company].fingerprint() != expected["v1"] or plan.v2[company].fingerprint() != expected["v2"]:
                raise RuntimeError(f"RO5 plan for {seed} overlap {overlap_index} {company} no longer matches the saved fixture")
            company_rows, entries, answers = export_company(
                clients[company], plan, record, company, universes[seed], directory, entry["ledger"], EXPORT_DIRECTORY,
                seed, overlap_index, contract,
            )
            entry["rows"].extend(company_rows)
            exported.step(len(company_rows))
            for item in entries:
                # Each stack has accounts of its own, so an export is searched for the identities of its own stack.
                item["directory"] = directory
            entry["index"].extend(entries)
            entry["oracle"].update(answers)
        done = sum(len(item["rows"]) for item in per_seed.values())
        log.progress(exports=done, violations=sum(
            item["ledger"].violation_count(name) for item in per_seed.values() for name in EXPORT_FIELD))
        event(f"exports {seed} overlap {overlap_index}: {done} so far", eta=eta_text(position, len(mine), started))

    payload = {
        "per_seed": {
            str(seed): {"rows": entry["rows"], "index": entry["index"], "oracle": entry["oracle"],
                        "ledger": entry["ledger"].to_dict()}
            for seed, entry in per_seed.items()
        },
    }
    if args.shard_out:
        sharding.write_shard(args.shard_out, STUDY, payload, seeds=sorted(per_seed))
        event("shard written", seeds=len(per_seed), directory=args.shard_out)
        return 0
    return _finish(log, config, per_seed, records, directory)


def _merge(args: argparse.Namespace, log: Any) -> int:
    config = load_json_config("ro5_relations.yaml")
    shards = sharding.read_shards(args.merge_from, STUDY)
    sharding.merged_seeds(shards)
    per_seed: dict[int, dict[str, Any]] = {}
    for shard in shards:
        for seed, entry in shard["data"]["per_seed"].items():
            per_seed[int(seed)] = {
                "rows": entry["rows"], "index": entry["index"], "oracle": entry["oracle"],
                "ledger": Ledger.from_dict(entry["ledger"]),
            }
    event("merging shards", shards=len(shards), seeds=len(per_seed))
    first = next(iter(per_seed.values()))["index"][0]["directory"]
    return _finish(log, config, per_seed, load_fixture_records(), first)


def _finish(
    log: Any, config: Mapping[str, Any], per_seed: Mapping[int, Mapping[str, Any]],
    records: list[Mapping[str, Any]], directory: Mapping[str, Any],
) -> int:
    """Index, oracle, metrics and evidence; shared by an undivided run and a merge of shards."""
    order = sorted(per_seed)
    ledger = Ledger()
    rows: list[dict[str, Any]] = []
    index: list[dict[str, Any]] = []
    oracle: dict[str, Any] = {}
    for seed in order:
        entry = per_seed[seed]
        ledger.merge(entry["ledger"])
        rows.extend(entry["rows"])
        index.extend(entry["index"])
        oracle.update(entry["oracle"])
    seeds_present = sorted({record["seed"] for record in records})

    log.stage("writing_export_index", exports=len(rows))
    known_ids = sorted({
        value for record in records for company in COMPANIES
        for value in (record["documents"][company]["document_id"], record["documents"][company]["company_id"],
                      record["documents"][company]["user_id"],
                      record["documents"][company]["v1"]["history_id"], record["documents"][company]["v2"]["history_id"])
    })
    (EXPORT_DIRECTORY / "index.json").write_text(
        json.dumps({"exports": index, "known_ids": known_ids, "directory": directory}, indent=1, ensure_ascii=False),
        encoding="utf-8", newline="\n")
    (EXPORT_DIRECTORY / "oracle.json").write_text(json.dumps(oracle, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")

    shortened = len(records) < len(seeds_present) * len(config["scenarios"]["overlap_levels"]) or len(seeds_present) < 10
    metrics, verdict = summarise(rows, ledger, shortened)
    metrics["class_entries"] = sum(len(item["classes"]) for item in oracle.values())
    log.stage("writing_evidence")
    write_ro5("export_contract.json", rows, metrics, verdict, [
        "The export is a PCA-facing exchange contract; it discloses selectively and is not anonymous.",
        "A custom property is shared under the company's own name, and created_by holds a person's name or email.",
        "The relations hold for the generated mappings only.",
    ])
    event(f"export contract: {len(rows)} exports, recall {metrics['required_field_recall']}, verdict {verdict}")
    return 1 if verdict == "not_supported" else 0


if __name__ == "__main__":
    raise SystemExit(main())
