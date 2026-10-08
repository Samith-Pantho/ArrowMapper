#!/usr/bin/env python3
"""RO4 concurrent saves, under one backend worker and under several.

Two simultaneous saves of one document both read the same latest version, compute
the same next number and race to insert it; the loser violates the unique
constraint ``uk_document_version`` and the broad handler returns HTTP 500. There is
no row lock, no optimistic version column and no retry (fact 3).

The save path contains no ``await``, so under the single ``uvicorn`` worker of the
deployed Compose file the read-compute-commit sequence cannot interleave and
parallel saves simply queue (fact 4). A concurrency test against that default proves
nothing about the constraint, so the study runs both configurations and reports
both: the single-worker result is the deployed behaviour, the multi-worker result is
the one that exercises the race, and attributing the first to design would be wrong.

Run it once per configuration; each invocation writes its own partial result and
rewrites ``concurrent_saves.json`` from whichever partials exist, so a run that only
reached one configuration is reported as incomplete rather than as a pass:

    ARROWMAPPER_RO4_BACKEND_WORKERS=1 python ro4_concurrent_save.py --mode single
    ARROWMAPPER_RO4_BACKEND_WORKERS=4 python ro4_concurrent_save.py --mode multi

``run_validations.sh`` restarts the backend with
``docker-compose.validation.ro4-workers.yml`` between the two.
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Mapping

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
REPO_ROOT = EVALUATION_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common import sharding
from validation.common.evidence import write_json_atomic
from validation.common.ro1 import build_registered_cases
from validation.common.ro4 import (
    OUTPUT_ROOT, Ro4ApiClient, backend_worker_configuration, load_json_config, registered_seeds,
    require_ro4_environment, verify_ro4_config_hashes, write_ro4,
)
from validation.common.ro4_db import (
    assert_empty_evaluation_database, connection, document_snapshot, reset_ro4_documents,
)
from validation.common.ro4_fixture import install_fixture, load_study_inputs, teardown_fixture
from validation.common.ro4_log import current, event, run_logged
from validation.common.ro4_model import check_chain

STUDY = "ro4_concurrent_save"
PARTIAL_ROOT = OUTPUT_ROOT / "artifacts"
MODES = {"single": "concurrent_single.json", "multi": "concurrent_multi.json"}


OUTCOMES = ("conflict", "contended", "serialised", "unregistered")


def classify(codes: list[int], versions_added: int, chain: list[str], *, base_version_sent: bool = False) -> str:
    """Name what one batch did, against the registered expectation of fact 3.

    With two saves a batch is a conflict (one 200, one 500) or serialised (both won). With more, a save
    that arrives after the first commit can win too, so a batch in which several won and some were
    refused is contended: the race happened, and each 200 still explains one new version.
    """
    if chain or any(code not in (200, 500) for code in codes):
        return "unregistered"
    wins = codes.count(200)
    if versions_added != wins or wins == 0:
        return "unregistered"
    if base_version_sent:
        # Every save names the version it edited, and only one of them can still be the latest: a second
        # winner means a save made from an out-of-date version was accepted.
        return "conflict" if wins == 1 else "unregistered"
    if wins == len(codes):
        return "serialised"          # every save won: the requests did not overlap
    if wins == 1:
        return "conflict"            # one 200, the rest 500: the registered conflict outcome
    return "contended"


def with_base_version(content: Mapping[str, Any], base_version: str | None) -> dict[str, Any]:
    """The document as the editor sends it: the version it was loaded from sits beside the sections."""
    payload = dict(content)
    if base_version:
        payload["Version"] = str(base_version)
    return payload


def class_key(section: Mapping[str, Any]) -> str:
    pca_class = section.get("pcaClass") or {}
    return str(pca_class.get("classUri") or pca_class.get("pcaUri") or section.get("id", ""))


def rows_in(content: Mapping[str, Any]) -> int:
    return sum(len(s.get("qualities", [])) + len(s.get("activities", [])) for s in content.get("sections", []))


def race_content(pools: Any, validate: Any, max_classes: int) -> tuple[dict[str, Any], dict[str, Any]]:
    """The largest document the gate passes: one section for each of up to ``max_classes`` classes.

    What two saves race over is the time between reading the newest version number and committing the
    new one, and that grows with the rows the save writes. A one-class document leaves a window of a few
    milliseconds that two saves usually miss; a document of many classes keeps it open far longer. Each
    class appears once, because two sections of one class are refused by a unique constraint (that is the
    transaction-failure study's trigger, not this one's). The merged document must validate as ``pass``;
    if it does not, the largest single payload is used and the summary says so.
    """
    import copy

    items = list(pools.items["pass"])
    sections: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in items:
        for section in item["content"].get("sections", []):
            key = class_key(section)
            if key not in seen and len(seen) < max_classes:
                seen.add(key)
                sections.append(copy.deepcopy(section))
    merged = copy.deepcopy(items[0]["content"])
    merged["sections"] = sections
    largest = max((item["content"] for item in items), key=rows_in)
    if len(sections) > 1 and validate(merged) == "pass":
        return merged, {"sections": len(sections), "rows": rows_in(merged), "validated_as": "pass", "merged": True}
    return copy.deepcopy(largest), {
        "sections": len(largest.get("sections", [])), "rows": rows_in(largest), "validated_as": "pass", "merged": False,
    }


def run_batches(seed: int, batches: int, width: int, shared: Mapping[str, Any]) -> list[dict[str, Any]]:
    config, admin, api, conn = shared["config"], shared["admin"], shared["api"], shared["conn"]
    log = current()
    log.stage("install_fixture", seed=seed, seed_number=f"{shared['position']}/{shared['total_seeds']}")
    reset_ro4_documents(conn)
    fixture = install_fixture(
        admin, api, seed, config=config, population=shared["population"],
        source_oracle=shared["source_oracle"], catalogue=shared["catalogue"],
        all_cases=shared["cases"], class_count=shared["class_count"] or 3,
    )
    document_id = str(api.create_document(f"RO4 concurrency {seed}")["document_id"])
    content, race_document = race_content(
        fixture.pools, api.validation_status, int(config["concurrency"].get("race_class_count", 1))
    )
    shared.setdefault("race_documents", []).append({"seed": seed, **race_document})
    event("race document", seed=seed, **race_document)
    send_base_version = bool(config["concurrency"].get("send_base_version", False))
    clients = []
    for _ in range(width):
        client = Ro4ApiClient.from_environment()
        client.login_fixture_user()
        clients.append(client)
    results: list[dict[str, Any]] = []
    log.stage("batches", seed=seed, batches=f"0/{batches}")
    for batch in range(batches):
        before = document_snapshot(conn, document_id)
        base_version = before["document"]["version_latest"] if send_base_version else None
        payload = with_base_version(content, base_version)
        barrier = threading.Barrier(width)

        def send(index: int) -> int:
            # A cheap request first, so each connection is open and authenticated when the barrier
            # releases the saves, and they reach the server together and not a connection set-up apart.
            clients[index].observe_versions(document_id)
            barrier.wait(timeout=30)
            return clients[index].observe_save(document_id, payload)["status_code"]

        with ThreadPoolExecutor(max_workers=width) as pool:
            codes = list(pool.map(send, range(width)))
        after = document_snapshot(conn, document_id)
        added = len(after["history"]) - len(before["history"])
        chain = check_chain(after["history"])
        results.append({
            "seed": seed, "batch": batch, "http_statuses": sorted(codes), "versions_added": added,
            "chain_defects": chain,
            "outcome": classify(codes, added, chain, base_version_sent=send_base_version),
            "base_version": base_version, "version_latest": after["document"]["version_latest"],
        })
        outcomes = {name: sum(r["outcome"] == name for r in results) for name in OUTCOMES}
        log.progress(batches=f"{batch + 1}/{batches}", **outcomes)
        if (batch + 1) % 25 == 0:
            event("batches", seed=seed, done=f"{batch + 1}/{batches}", **outcomes)
    log.stage("teardown_fixture", seed=seed)
    teardown_fixture(admin, fixture)
    return results


def merge(partials: dict[str, dict[str, Any]], config: Mapping[str, Any]) -> tuple[dict[str, Any], str, list[str]]:
    """Combine the per-configuration partials into the evidence and its verdict."""
    expected_batches = int(config["concurrency"]["batches_per_seed_per_mode"]) * len(registered_seeds())
    limitations: list[str] = []
    per_mode: dict[str, Any] = {}
    unregistered = 0
    for mode, partial in partials.items():
        batches = partial["batches"]
        counts = {name: sum(b["outcome"] == name for b in batches) for name in OUTCOMES}
        per_mode[mode] = {
            "workers": partial["configuration"]["declared_workers"], "batches": len(batches),
            "outcomes": counts, "configuration": partial["configuration"],
        }
        unregistered += counts["unregistered"]
        per_mode[mode]["base_version_sent"] = bool(partial.get("base_version_sent", False))
        if len(batches) < expected_batches:
            limitations.append(f"{mode}: {len(batches)} of {expected_batches} registered batches ran.")
    missing = [mode for mode in MODES if mode not in partials]
    if missing:
        limitations.append(f"Configurations not run: {missing}.")
    multi = per_mode.get("multi")
    if unregistered:
        verdict = "not_supported"
    elif missing or any(item["batches"] < expected_batches for item in per_mode.values()):
        verdict = "pending"
    elif multi and multi["outcomes"]["conflict"] + multi["outcomes"]["contended"] != multi["batches"]:
        verdict = "partially_supported"
        limitations.append(
            f"{multi['outcomes']['serialised']} of {multi['batches']} multi-worker batches did not overlap, "
            "so every save won; no duplicate number and no gap occurred. The registered expectation is that "
            "a batch races and at least one save is refused, so this is reported as a shortfall of the race, "
            "not as a defect."
        )
    else:
        verdict = "supported"
    single = per_mode.get("single")
    if single and single["base_version_sent"]:
        limitations.append(
            "Every save carried the version it edited, so in both configurations exactly one save of a batch can "
            "win and the others are refused as out of date; the number of workers decides only whether the "
            "requests meet at the same moment. A batch with a second winner is counted as unregistered."
        )
    elif single and (single["outcomes"]["conflict"] or single["outcomes"]["contended"]):
        limitations.append(
            "The single-worker configuration produced a conflict, which contradicts fact 4; the reading of the "
            "save path is wrong or the stack was not single-worker."
        )
    return {"configurations": per_mode}, verdict, limitations


def main() -> int:
    mode_only = argparse.ArgumentParser(add_help=False)
    mode_only.add_argument("--mode", choices=sorted(MODES))
    mode_only.add_argument("--merge-from")
    known, _ = mode_only.parse_known_args()
    # One log and status file per configuration, so a single-worker and a multi-worker pass never overwrite each other.
    label = "merge" if known.merge_from else (known.mode or "unspecified")
    return run_logged(f"ro4_concurrent_save_{label}", _main)


def _main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=sorted(MODES), default=None)
    parser.add_argument("--batches", type=int, default=None, help="batches per seed; fewer leaves the verdict pending")
    parser.add_argument("--class-count", type=int, default=None)
    sharding.add_arguments(parser)
    args = parser.parse_args()
    if not args.merge_from and not args.mode:
        parser.error("--mode is required unless --merge-from is given")
    config = load_json_config("ro4_operations.yaml")
    spec = config["concurrency"]
    log = current()

    if args.merge_from:
        verify_ro4_config_hashes()
        partials: dict[str, dict[str, Any]] = {}
        for mode in MODES:
            try:
                shards = sharding.read_shards(args.merge_from, STUDY, suffix=mode)
            except FileNotFoundError:
                continue
            sharding.merged_seeds(shards)
            first = shards[0]["data"]
            batches = sharding.order_by_seed(
                [item for shard in shards for item in shard["data"]["batches"]], registered_seeds()
            )
            races = sharding.order_by_seed(
                [item for shard in shards for item in shard["data"]["race_documents"]], registered_seeds()
            )
            partials[mode] = {
                "mode": mode, "configuration": first["configuration"], "batch_width": first["batch_width"],
                "batches": batches, "race_documents": races, "base_version_sent": first["base_version_sent"],
            }
            event("merging shards", mode=mode, shards=len(shards), batches=len(batches))
    else:
        require_ro4_environment()
        wanted_workers = int(spec["single_worker_count"] if args.mode == "single" else spec["multi_worker_count"])
        configuration = backend_worker_configuration()
        if configuration["declared_workers"] != wanted_workers:
            raise SystemExit(
                f"--mode {args.mode} needs ARROWMAPPER_RO4_BACKEND_WORKERS={wanted_workers}, "
                f"found {configuration['declared_workers']}; run_validations.sh sets it when it restarts the backend."
            )
        batches = args.batches or int(spec["batches_per_seed_per_mode"])
        width = int(spec["batch_width"])
        if args.class_count is None:
            args.class_count = int(spec.get("race_class_count", 3))
        log.stage("loading_inputs")
        event("configuration", mode=args.mode, workers=configuration["declared_workers"], batches_per_seed=batches,
              batch_width=width)

        population, source_oracle, catalogue = load_study_inputs(REPO_ROOT, PACKAGE_ROOT)
        all_seeds = registered_seeds()
        cases = build_registered_cases(population, all_seeds)
        chosen = sharding.select(all_seeds, args.seed_indexes)
        admin = Ro4ApiClient.from_environment(); admin.login_fixture_admin()
        api = Ro4ApiClient.from_environment(); api.login_fixture_user()
        results: list[dict[str, Any]] = []
        with connection() as conn:
            assert_empty_evaluation_database(conn)
            shared = {
                "config": config, "admin": admin, "api": api, "conn": conn, "population": population,
                "source_oracle": source_oracle, "catalogue": catalogue, "cases": cases,
                "class_count": args.class_count, "race_documents": [],
            }
            for position, seed in chosen:
                shared["position"], shared["total_seeds"] = position, len(all_seeds)
                results.extend(run_batches(seed, batches, width, shared))
                event("seed finished", seed=seed, seed_number=f"{position}/{len(all_seeds)}", batches_so_far=len(results))
            log.stage("resetting_documents")
            reset_ro4_documents(conn)

        partial = {
            "mode": args.mode, "configuration": configuration, "batch_width": width, "batches": results,
            "race_documents": shared["race_documents"],
            "base_version_sent": bool(spec.get("send_base_version", False)),
        }
        if args.shard_out:
            sharding.write_shard(args.shard_out, STUDY, partial, seeds=[s for _, s in chosen], suffix=args.mode)
            event("shard written", mode=args.mode, seeds=len(chosen), directory=args.shard_out)
            return 0
        PARTIAL_ROOT.mkdir(parents=True, exist_ok=True)
        write_json_atomic(PARTIAL_ROOT / MODES[args.mode], partial)
        partials = {
            mode: json.loads((PARTIAL_ROOT / name).read_text(encoding="utf-8"))
            for mode, name in MODES.items() if (PARTIAL_ROOT / name).is_file()
        }
    metrics, verdict, limitations = merge(partials, config)
    limitations.append(spec["registered_expectation"])
    write_ro4("concurrent_saves.json", {"partials": partials}, metrics, verdict, limitations)
    event("done", mode=args.mode or "merge", batches=sum(len(p["batches"]) for p in partials.values()), verdict=verdict)
    return 1 if verdict == "not_supported" else 0


if __name__ == "__main__":
    raise SystemExit(main())
