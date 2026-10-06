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

from validation.common.evidence import write_json_atomic
from validation.common.ro1 import build_registered_cases
from validation.common.ro4 import (
    OUTPUT_ROOT, Ro4ApiClient, backend_worker_configuration, load_json_config, registered_seeds,
    require_ro4_environment, write_ro4,
)
from validation.common.ro4_db import (
    assert_empty_evaluation_database, connection, document_snapshot, reset_ro4_documents,
)
from validation.common.ro4_fixture import install_fixture, load_study_inputs, teardown_fixture
from validation.common.ro4_log import current, event, run_logged
from validation.common.ro4_model import check_chain

PARTIAL_ROOT = OUTPUT_ROOT / "artifacts"
MODES = {"single": "concurrent_single.json", "multi": "concurrent_multi.json"}


def classify(codes: list[int], versions_added: int, chain: list[str]) -> str:
    """Name what one batch did, against the registered expectation of fact 3."""
    if chain or any(code not in (200, 500) for code in codes):
        return "unregistered"
    if versions_added != codes.count(200):
        return "unregistered"
    if codes.count(200) == 1 and codes.count(500) == len(codes) - 1:
        return "conflict"            # one 200, the rest 500: the registered conflict outcome
    if codes.count(500) == 0:
        return "serialised"          # every save won: the requests did not overlap
    return "unregistered"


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
    content = fixture.pools.pick("pass", seed)["content"]
    clients = []
    for _ in range(width):
        client = Ro4ApiClient.from_environment()
        client.login_fixture_user()
        clients.append(client)
    results: list[dict[str, Any]] = []
    log.stage("batches", seed=seed, batches=f"0/{batches}")
    for batch in range(batches):
        before = document_snapshot(conn, document_id)
        barrier = threading.Barrier(width)

        def send(index: int) -> int:
            barrier.wait(timeout=30)
            return clients[index].observe_save(document_id, content)["status_code"]

        with ThreadPoolExecutor(max_workers=width) as pool:
            codes = list(pool.map(send, range(width)))
        after = document_snapshot(conn, document_id)
        added = len(after["history"]) - len(before["history"])
        chain = check_chain(after["history"])
        results.append({
            "seed": seed, "batch": batch, "http_statuses": sorted(codes), "versions_added": added,
            "chain_defects": chain, "outcome": classify(codes, added, chain),
            "version_latest": after["document"]["version_latest"],
        })
        outcomes = {name: sum(r["outcome"] == name for r in results) for name in ("conflict", "serialised", "unregistered")}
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
        counts = {name: sum(b["outcome"] == name for b in batches) for name in ("conflict", "serialised", "unregistered")}
        per_mode[mode] = {
            "workers": partial["configuration"]["declared_workers"], "batches": len(batches),
            "outcomes": counts, "configuration": partial["configuration"],
        }
        unregistered += counts["unregistered"]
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
    elif multi and multi["outcomes"]["conflict"] != multi["batches"]:
        verdict = "partially_supported"
        limitations.append(
            f"{multi['outcomes']['serialised']} of {multi['batches']} multi-worker batches did not overlap, "
            "so every save won; no duplicate number and no gap occurred. The registered expectation is one 200 "
            "and one 500 per batch, so this is reported as a shortfall of the race, not as a defect."
        )
    else:
        verdict = "supported"
    single = per_mode.get("single")
    if single and single["outcomes"]["conflict"]:
        limitations.append(
            "The single-worker configuration produced a conflict, which contradicts fact 4; the reading of the "
            "save path is wrong or the stack was not single-worker."
        )
    return {"configurations": per_mode}, verdict, limitations


def main() -> int:
    mode_only = argparse.ArgumentParser(add_help=False)
    mode_only.add_argument("--mode", choices=sorted(MODES))
    known, _ = mode_only.parse_known_args()
    # One log and status file per configuration, so a single-worker and a multi-worker pass never overwrite each other.
    return run_logged(f"ro4_concurrent_save_{known.mode or 'unspecified'}", _main)


def _main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=sorted(MODES), required=True)
    parser.add_argument("--batches", type=int, default=None, help="batches per seed; fewer leaves the verdict pending")
    parser.add_argument("--class-count", type=int, default=None)
    args = parser.parse_args()
    require_ro4_environment()
    config = load_json_config("ro4_operations.yaml")
    spec = config["concurrency"]
    wanted_workers = int(spec["single_worker_count"] if args.mode == "single" else spec["multi_worker_count"])
    configuration = backend_worker_configuration()
    if configuration["declared_workers"] != wanted_workers:
        raise SystemExit(
            f"--mode {args.mode} needs ARROWMAPPER_RO4_BACKEND_WORKERS={wanted_workers}, "
            f"found {configuration['declared_workers']}; run_validations.sh sets it when it restarts the backend."
        )
    batches = args.batches or int(spec["batches_per_seed_per_mode"])
    width = int(spec["batch_width"])
    log = current()
    log.stage("loading_inputs")
    event("configuration", mode=args.mode, workers=configuration["declared_workers"], batches_per_seed=batches,
          batch_width=width)

    population, source_oracle, catalogue = load_study_inputs(REPO_ROOT, PACKAGE_ROOT)
    seeds = registered_seeds()
    cases = build_registered_cases(population, seeds)
    admin = Ro4ApiClient.from_environment(); admin.login_fixture_admin()
    api = Ro4ApiClient.from_environment(); api.login_fixture_user()
    results: list[dict[str, Any]] = []
    with connection() as conn:
        assert_empty_evaluation_database(conn)
        shared = {
            "config": config, "admin": admin, "api": api, "conn": conn, "population": population,
            "source_oracle": source_oracle, "catalogue": catalogue, "cases": cases,
            "class_count": args.class_count,
        }
        for position, seed in enumerate(seeds, start=1):
            shared["position"], shared["total_seeds"] = position, len(seeds)
            results.extend(run_batches(seed, batches, width, shared))
            event("seed finished", seed=seed, seed_number=f"{position}/{len(seeds)}", batches_so_far=len(results))
        log.stage("resetting_documents")
        reset_ro4_documents(conn)

    PARTIAL_ROOT.mkdir(parents=True, exist_ok=True)
    write_json_atomic(PARTIAL_ROOT / MODES[args.mode], {
        "mode": args.mode, "configuration": configuration, "batch_width": width, "batches": results,
    })
    partials = {
        mode: json.loads((PARTIAL_ROOT / name).read_text(encoding="utf-8"))
        for mode, name in MODES.items() if (PARTIAL_ROOT / name).is_file()
    }
    metrics, verdict, limitations = merge(partials, config)
    limitations.append(spec["registered_expectation"])
    write_ro4("concurrent_saves.json", {"partials": partials}, metrics, verdict, limitations)
    event("done", mode=args.mode, batches=len(results), verdict=verdict)
    return 1 if verdict == "not_supported" else 0


if __name__ == "__main__":
    raise SystemExit(main())
