#!/usr/bin/env python3
"""RO4 rollback and crash-consistency injections.

A malformed payload cannot show rollback, because nothing is written before the
request fails. Rollback needs an input the gate accepts and the database refuses.
Two are registered:

* **duplicate URI** (the rollback trigger): two sections that share one class URI
  validate as ``pass`` on every layer and then violate a unique constraint at the
  flush, after the history row has been written. At least 100 injections per seed.
* **over-long unit** (a confirmatory case): a unit symbol longer than its column.

Each must return 500, leave zero version-scoped rows, and leave exactly one
``DOCUMENT_UPDATE`` error audit row and no success row. The save after the batch
must succeed with the next version number, which shows the rolled-back attempts
consumed none.

A crash probe then kills the backend container shortly after a save is sent and
inspects what survived. The version commits first and the audit row is written
afterwards in its own transaction, so a crash between the two leaves a committed
version with no audit row (invariant 12). The window is milliseconds wide; the
study reports how many probes landed in it. A probe that cannot reach the window
is reported as a limit of the probe's resolution, not as a refutation of the
registered reading of the code (fact 8) and not as a pass.
"""

from __future__ import annotations

import argparse
import random
import sys
import threading
import time
from pathlib import Path
from typing import Any, Mapping

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
REPO_ROOT = EVALUATION_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common import sharding
from validation.common.ro1 import build_registered_cases
from validation.common.ro4 import (
    Ro4ApiClient, await_store_ready, kill_backend, load_json_config, registered_seeds,
    require_ro4_environment, restart_backend, verify_ro4_config_hashes, write_ro4,
)
from validation.common.ro4_db import (
    assert_empty_evaluation_database, connection, document_snapshot, global_row_counts,
    orphan_rows, reset_ro4_documents,
)
from validation.common.ro4_log import current, event, run_logged
from validation.common.ro4_fixture import (
    duplicate_class_payload, install_fixture, load_study_inputs, overlong_unit_payload,
    teardown_fixture,
)
from validation.common.ro4_model import check_chain

STUDY = "ro4_transaction_failure"
ERROR_AUDIT = "DOCUMENT_UPDATE|error"
SUCCESS_AUDIT = "DOCUMENT_UPDATE|success"


def inject(
    api: Ro4ApiClient, conn: Any, document_id: str, content: Mapping[str, Any], trigger: str,
) -> dict[str, Any]:
    before = document_snapshot(conn, document_id)
    rows_before = global_row_counts(conn)
    result = api.observe_save(document_id, content)
    after = document_snapshot(conn, document_id)
    rows_after = global_row_counts(conn)
    audit = {
        key: int(after["audit"].get(key, 0)) - int(before["audit"].get(key, 0))
        for key in set(before["audit"]) | set(after["audit"])
        if after["audit"].get(key, 0) != before["audit"].get(key, 0)
    }
    rows_added = {key: rows_after[key] - rows_before[key] for key in rows_after}
    clean = (
        result["status_code"] == 500
        and len(after["history"]) == len(before["history"])
        and all(value == 0 for value in rows_added.values())
        and audit == {ERROR_AUDIT: 1}
        and after["document"]["version_latest"] == before["document"]["version_latest"]
    )
    return {
        "trigger": trigger, "http": result["status_code"], "rows_added": rows_added,
        "audit_delta": audit, "version_latest_unchanged":
            after["document"]["version_latest"] == before["document"]["version_latest"],
        "rolled_back_cleanly": clean,
    }


def crash_probe(
    seed: int, probe: int, api: Ro4ApiClient, conn: Any, document_id: str, content: Mapping[str, Any],
    delay_range: tuple[int, int], rng: random.Random,
) -> dict[str, Any]:
    before = document_snapshot(conn, document_id)
    delay = rng.uniform(*delay_range) / 1000.0
    outcome: dict[str, Any] = {}

    def send() -> None:
        try:
            outcome["result"] = api.observe_save(document_id, content)
        except Exception as exc:  # the connection is cut by the kill; that is the point
            outcome["error"] = type(exc).__name__

    event("crash probe", seed=seed, probe=probe, delay_ms=round(delay * 1000, 1))
    sender = threading.Thread(target=send)
    sender.start()
    time.sleep(delay)
    killed = kill_backend()
    sender.join(timeout=90)
    restarted = restart_backend()
    if restarted:
        api.login_fixture_user()
    after = document_snapshot(conn, document_id)
    added = len(after["history"]) - len(before["history"])
    success_added = int(after["audit"].get(SUCCESS_AUDIT, 0)) - int(before["audit"].get(SUCCESS_AUDIT, 0))
    if added == 0:
        kind = "no_version_committed"
    elif success_added >= added:
        kind = "committed_with_audit"
    else:
        kind = "committed_without_audit"
    event("crash probe outcome", seed=seed, probe=probe, outcome=kind, restarted=restarted)
    partial = [
        row for row in after["history"][len(before["history"]):]
        if row["ontology_rows"] == 0 and row["status"] in {"pass", "warning"}
        and any(sec.get("pcaClass", {}).get("classUri") for sec in content.get("sections", []))
    ]
    return {
        "seed": seed, "probe": probe, "delay_ms": round(delay * 1000, 1), "killed": killed,
        "restarted": restarted, "client_saw": outcome.get("error") or outcome.get("result", {}).get("status_code"),
        "outcome": kind, "versions_added": added, "partial_version_rows": len(partial),
        "chain_defects": check_chain(after["history"]),
    }


def run_seed(seed: int, injections: int, overlong: int, probes: int, shared: Mapping[str, Any]) -> dict[str, Any]:
    config, api, admin, conn = shared["config"], shared["api"], shared["admin"], shared["conn"]
    spec = config["transaction_failure"]
    log = current()
    log.stage("install_fixture", seed=seed, seed_number=f"{shared['position']}/{shared['total_seeds']}")
    reset_ro4_documents(conn)
    fixture = install_fixture(
        admin, api, seed, config=config, population=shared["population"],
        source_oracle=shared["source_oracle"], catalogue=shared["catalogue"],
        all_cases=shared["cases"], class_count=shared["class_count"] or 3,
    )
    pools = fixture.pools
    document_id = str(api.create_document(f"RO4 failure {seed}")["document_id"])
    cases: list[dict[str, Any]] = []
    duplicate = duplicate_class_payload(pools.pick("pass", 0))
    log.stage("duplicate_uri_injections", seed=seed, injections=f"0/{injections}")
    for number in range(injections):
        cases.append({"seed": seed, "injection": number, **inject(api, conn, document_id, duplicate, "duplicate_uri")})
        log.progress(injections=f"{number + 1}/{injections}", unclean=sum(not c["rolled_back_cleanly"] for c in cases))
        if (number + 1) % 25 == 0:
            event("injections", seed=seed, trigger="duplicate_uri", done=f"{number + 1}/{injections}",
                  unclean=sum(not c["rolled_back_cleanly"] for c in cases))
    long_payload = overlong_unit_payload(pools.pick("pass", 1), int(spec["overlong_unit_length"]))
    log.stage("overlong_unit_injections", seed=seed, injections=f"0/{overlong}")
    for number in range(overlong):
        cases.append({"seed": seed, "injection": number, **inject(api, conn, document_id, long_payload, "overlong_unit")})
    log.stage("follow_up_save", seed=seed)
    follow = api.observe_save(document_id, pools.pick("pass", 2)["content"])
    snapshot = document_snapshot(conn, document_id)
    next_version = snapshot["history"][-1]["version"] if snapshot["history"] else None
    chain = check_chain(snapshot["history"])
    rng = random.Random(seed)
    low, high = (int(value) for value in spec["crash_probe_delay_milliseconds"])
    crashes = []
    log.stage("crash_probes", seed=seed, probes=f"0/{probes}")
    for number in range(probes):
        crashes.append(crash_probe(seed, number, api, conn, document_id, pools.pick("pass", 3 + number)["content"], (low, high), rng))
        await_store_ready(api, pools.pick("pass", 0)["content"])
    log.stage("teardown_fixture", seed=seed)
    teardown_fixture(admin, fixture)
    event("seed finished", seed=seed, injections=len(cases),
          unclean=sum(not c["rolled_back_cleanly"] for c in cases), crash_probes=len(crashes))
    return {
        "cases": cases, "crash_probes": crashes,
        "follow_up_save": {"http": follow["status_code"], "version": next_version, "chain_defects": chain},
        "orphan_rows": orphan_rows(conn),
    }


def main() -> int:
    return run_logged("ro4_transaction_failure", _main)


def _main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--injections", type=int, default=None, help="duplicate-URI injections per seed")
    parser.add_argument("--class-count", type=int, default=None)
    parser.add_argument("--skip-crash-probe", action="store_true")
    sharding.add_arguments(parser)
    args = parser.parse_args()
    config = load_json_config("ro4_operations.yaml")
    spec = config["transaction_failure"]
    registered = int(spec["duplicate_uri_injections_per_seed"])
    injections = args.injections or registered
    overlong = int(spec["overlong_unit_injections_per_seed"])
    probes = 0 if args.skip_crash_probe else int(spec["crash_probe_attempts_per_seed"])
    log = current()

    if args.merge_from:
        verify_ro4_config_hashes()
        shards = sharding.read_shards(args.merge_from, STUDY)
        sharding.merged_seeds(shards)
        merged = {
            int(seed): result for shard in shards for seed, result in shard["data"]["per_seed"].items()
        }
        per_seed = {seed: merged[seed] for seed in registered_seeds() if seed in merged}
        event("merging shards", shards=len(shards), seeds=len(per_seed))
    else:
        require_ro4_environment()
        log.stage("loading_inputs")
        event("configuration", duplicate_uri_injections_per_seed=injections, registered=registered,
              overlong_unit_injections_per_seed=overlong, crash_probes_per_seed=probes)

        population, source_oracle, catalogue = load_study_inputs(REPO_ROOT, PACKAGE_ROOT)
        all_seeds = registered_seeds()
        cases_all = build_registered_cases(population, all_seeds)
        chosen = sharding.select(all_seeds, args.seed_indexes)
        log.stage("logging_in")
        admin = Ro4ApiClient.from_environment(); admin.login_fixture_admin()
        api = Ro4ApiClient.from_environment(); api.login_fixture_user()
        per_seed: dict[int, dict[str, Any]] = {}
        with connection() as conn:
            assert_empty_evaluation_database(conn)
            shared = {
                "config": config, "api": api, "admin": admin, "conn": conn, "population": population,
                "source_oracle": source_oracle, "catalogue": catalogue, "cases": cases_all,
                "class_count": args.class_count,
            }
            for position, seed in chosen:
                shared["position"], shared["total_seeds"] = position, len(all_seeds)
                per_seed[seed] = run_seed(seed, injections, overlong, probes, shared)
            log.stage("resetting_documents")
            reset_ro4_documents(conn)
        if args.shard_out:
            sharding.write_shard(args.shard_out, STUDY, {"per_seed": per_seed}, seeds=[s for _, s in chosen])
            event("shard written", seeds=len(chosen), directory=args.shard_out)
            return 0
    return _aggregate(per_seed, registered, probes)


def _aggregate(per_seed: dict[int, dict[str, Any]], registered: int, probes: int) -> int:
    partial_seeds = not sharding.is_complete(list(per_seed), registered_seeds())
    cases = [case for result in per_seed.values() for case in result["cases"]]
    crashes = [probe for result in per_seed.values() for probe in result["crash_probes"]]
    failures = [case for case in cases if not case["rolled_back_cleanly"]]
    duplicate_counts = {seed: sum(c["trigger"] == "duplicate_uri" for c in r["cases"]) for seed, r in per_seed.items()}
    short = {seed: count for seed, count in duplicate_counts.items() if count < registered}
    follow_ups_ok = all(
        r["follow_up_save"]["http"] == 200 and not r["follow_up_save"]["chain_defects"] for r in per_seed.values()
    )
    orphans = sum(r["orphan_rows"] for r in per_seed.values()) + sum(c["partial_version_rows"] for c in crashes)
    chain_defects = sum(len(c["chain_defects"]) for c in crashes)
    if failures or orphans or not follow_ups_ok or chain_defects:
        verdict = "not_supported"
    elif short or partial_seeds:
        verdict = "pending"
    else:
        verdict = "supported"
    observed_i12 = sum(c["outcome"] == "committed_without_audit" for c in crashes)
    limitations = [
        "The crash probe kills the backend a few tens of milliseconds into a save; the window between the "
        "version commit and the audit write is far narrower, so landing in it is reported, not assumed. "
        "A probe that never lands there measures the probe's resolution; it does not refute the registered "
        "reading of the code (fact 8) and it is not evidence that the ordering is safe."
    ]
    if probes and not observed_i12:
        limitations.append(
            f"None of {len(crashes)} crash probes landed between the version commit and the audit write "
            "(invariant 12 observed 0 times)."
        )
    if not probes:
        limitations.append("The crash probe was skipped.")
    if short:
        limitations.append(f"Seeds below the registered {registered} duplicate-URI injections: {short}")
    if partial_seeds:
        limitations.append(f"Partial run: {len(per_seed)} of {len(registered_seeds())} registered seeds.")
    write_ro4(
        "transaction_failures.json",
        {"per_seed": per_seed},
        {
            "injections": len(cases), "duplicate_uri_injections": sum(duplicate_counts.values()),
            "overlong_unit_injections": sum(c["trigger"] == "overlong_unit" for c in cases),
            "rolled_back_cleanly": len(cases) - len(failures), "unclean_rollbacks": len(failures),
            "follow_up_saves_succeeded_with_clean_chain": follow_ups_ok, "orphan_rows": orphans,
            "crash_probes": len(crashes),
            "crash_outcomes": {kind: sum(c["outcome"] == kind for c in crashes) for kind in (
                "no_version_committed", "committed_with_audit", "committed_without_audit")},
            "invariant_12_observed": observed_i12,
            "invariant_13_error_audit_rows_without_version": sum(
                1 for case in cases if case["audit_delta"] == {ERROR_AUDIT: 1}
            ),
        },
        verdict, limitations,
    )
    event("done", injections=len(cases), unclean=len(failures), verdict=verdict)
    return 1 if verdict == "not_supported" else 0


if __name__ == "__main__":
    raise SystemExit(main())
