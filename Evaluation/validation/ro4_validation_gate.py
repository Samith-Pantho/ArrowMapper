#!/usr/bin/env python3
"""RO4 save-gate decision classes and gate controls.

The gate must save ``pass`` and ``warning``, refuse ``error`` with 422, and refuse
``incomplete`` (the store unreachable) with 503, and a refused save must leave no
version-scoped row. Five decision classes are exercised, at least 100 attempts
each, spread over the ten registered seeds, with the expected HTTP status and
database effect fixed by ``config/ro4_decision_table.yaml`` before any call.

The ``incomplete`` class needs the store stopped, so it runs in its own pass inside
one outage window per seed. The ``unavailable_mid_sequence`` class stops the store
after a successful save, attempts several saves, restarts it, confirms it ready and
requires the next save to succeed. The harness controls the container and confirms
it healthy and ready before the sequence continues.

Four controls sit beside them: a forged verdict, a malformed payload, an empty
section list and a legacy-shaped payload. The last two are registered consequences
of the gate reading different keys than persistence does (fact 10); they are
recorded with their counts, not scored as failures. Each is judged on the version
*its own* attempt committed, never on whichever version happens to be newest later.

The save that must succeed after each restart is the registered
``next_save_after_restart`` clause of the mid-sequence decision. It is recorded as
``post_outage_recovery_control``: a control, outside the confusion matrix and the
accuracy denominator, that still decides the claim because every one must succeed.
"""

from __future__ import annotations

import argparse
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
from validation.common.ro1 import build_registered_cases
from validation.common.ro4 import (
    Ro4ApiClient, await_store_ready, graphdb_unavailable, load_json_config, registered_seeds,
    require_ro4_environment, truncate_body, verify_ro4_config_hashes, write_ro4,
)
from validation.common.ro4_log import current, event, run_logged
from validation.common.ro4_db import (
    assert_empty_evaluation_database, connection, document_snapshot, global_row_counts,
    reset_ro4_documents,
)
from validation.common.ro4_fixture import (
    empty_sections_payload, forged_payload, install_fixture, legacy_shape, load_study_inputs,
    malformed_payload, teardown_fixture,
)


STUDY = "ro4_validation_gate"
RECOVERY_CONTROL = "post_outage_recovery_control"


def audit_delta(before: Mapping[str, Any], after: Mapping[str, Any]) -> dict[str, int]:
    keys = set(before["audit"]) | set(after["audit"])
    return {
        key: int(after["audit"].get(key, 0)) - int(before["audit"].get(key, 0))
        for key in sorted(keys) if after["audit"].get(key, 0) != before["audit"].get(key, 0)
    }


def attempt(
    api: Ro4ApiClient, conn: Any, document_id: str, content: Mapping[str, Any], decision: Mapping[str, Any],
    *, extra: Mapping[str, Any] | None = None, body_limit: int = 4000,
) -> dict[str, Any]:
    """Send one save and judge it against the registered decision for its class."""
    before_snapshot = document_snapshot(conn, document_id)
    before_rows = global_row_counts(conn)
    result = api.observe_save(document_id, content, extra=extra)
    after_snapshot = document_snapshot(conn, document_id)
    after_rows = global_row_counts(conn)
    versions_added = len(after_snapshot["history"]) - len(before_snapshot["history"])
    delta = audit_delta(before_snapshot, after_snapshot)
    stored = after_snapshot["history"][-1]["status"] if versions_added else None
    committed_ontology_rows = after_snapshot["history"][-1]["ontology_rows"] if versions_added else None
    expected_audit = decision.get("audit")
    persists = bool(decision["persists"])
    rows_added = {key: after_rows[key] - before_rows[key] for key in after_rows}
    matches = (
        result["status_code"] == decision["http"]
        and versions_added == (1 if persists else 0)
        and (stored == decision["validation_status"] if persists else True)
        and (delta.get(expected_audit, 0) == 1 if expected_audit else not delta)
        and (persists or all(value == 0 for value in rows_added.values()))
    )
    return {
        "class": decision["class"], "http": result["status_code"], "expected_http": decision["http"],
        "versions_added": versions_added, "stored_status": stored, "audit_delta": delta,
        "rows_added": rows_added, "matches": matches,
        "committed_error_or_incomplete": stored in {"error", "incomplete"},
        "ontology_rows_committed": committed_ontology_rows,
        "body": truncate_body(result["body"], body_limit) if result["status_code"] >= 400 else None,
    }


def run_seed(seed: int, attempts: int, shared: Mapping[str, Any]) -> list[dict[str, Any]]:
    config, table = shared["config"], shared["table"]
    api, admin, conn = shared["api"], shared["admin"], shared["conn"]
    limit = int(config["gate"]["response_body_capture_characters"])
    log = current()
    log.stage("install_fixture", seed=seed, seed_number=f"{shared['position']}/{shared['total_seeds']}")
    reset_ro4_documents(conn)
    fixture = install_fixture(
        admin, api, seed, config=config, population=shared["population"],
        source_oracle=shared["source_oracle"], catalogue=shared["catalogue"],
        all_cases=shared["cases"], class_count=shared["class_count"],
    )
    pools = fixture.pools
    event("fixture installed", seed=seed, classes=len(fixture.cases), pools=pools.sizes(),
          self_check_faults=len(fixture.self_check_faults))
    document_id = str(api.create_document(f"RO4 gate {seed}")["document_id"])
    ready_probe = pools.pick("pass", 0)["content"]
    observations: list[dict[str, Any]] = []
    decisions = {item["class"]: item for item in table["decisions"]}

    started = time.monotonic()
    for kind in ("pass", "warning", "error"):
        decision = decisions[kind]
        log.stage("decision_class", seed=seed, decision=kind, attempts=f"0/{attempts}")
        for number in range(attempts):
            record = attempt(api, conn, document_id, pools.pick(decision["payload"], number)["content"], decision, body_limit=limit)
            observations.append({"seed": seed, "attempt": number, **record})
            log.progress(attempts=f"{number + 1}/{attempts}", mismatches=sum(not o["matches"] for o in observations))
        event("decision class done", seed=seed, decision=kind, attempts=attempts,
              mismatches=sum(not o["matches"] for o in observations if o["class"] == kind))

    decision = decisions["incomplete"]
    log.stage("decision_class", seed=seed, decision="incomplete", attempts=f"0/{attempts}")
    with graphdb_unavailable():
        for number in range(attempts):
            record = attempt(api, conn, document_id, pools.pick("pass", number)["content"], decision, body_limit=limit)
            observations.append({"seed": seed, "attempt": number, **record})
            log.progress(attempts=f"{number + 1}/{attempts}")
    store_ready = await_store_ready(api, ready_probe)
    event("decision class done", seed=seed, decision="incomplete", attempts=attempts, store_ready=store_ready)

    decision = decisions["unavailable_mid_sequence"]
    windows = int(config["gate"]["outage_windows_per_seed"])
    per_window = int(config["gate"]["outage_window_attempts"])
    for window in range(windows):
        log.stage("outage_window", seed=seed, window=f"{window + 1}/{windows}")
        earlier = attempt(api, conn, document_id, pools.pick("pass", window)["content"], decisions["pass"], body_limit=limit)
        observations.append({"seed": seed, "attempt": f"window{window}-before", **earlier})
        with graphdb_unavailable():
            for number in range(per_window):
                record = attempt(api, conn, document_id, pools.pick("pass", number)["content"], decision, body_limit=limit)
                observations.append({"seed": seed, "attempt": f"window{window}-{number}", **record})
        store_ready = await_store_ready(api, ready_probe) and store_ready
        after = attempt(api, conn, document_id, pools.pick("pass", window + 1)["content"], decisions["pass"], body_limit=limit)
        after["class"] = RECOVERY_CONTROL
        after["expected_http"] = decision["next_save_after_restart"]
        after["matches"] = after["matches"] and after["http"] == decision["next_save_after_restart"]
        observations.append({"seed": seed, "attempt": f"window{window}-after", **after})
        event("outage window done", seed=seed, window=window + 1, next_save_http=after["http"],
              recovered=after["matches"])

    # Controls ------------------------------------------------------------
    log.stage("controls", seed=seed)
    error_item = pools.pick("error", seed)
    forged_content, forged_extra = forged_payload(error_item)
    controls = {item["id"]: item for item in table["controls"]}
    forged = attempt(
        api, conn, document_id, forged_content,
        {"class": "forged_verdict_control", "http": controls["forged_verdict"]["http"], "persists": False,
         "validation_status": None, "audit": controls["forged_verdict"]["audit"]},
        extra=forged_extra, body_limit=limit,
    )
    malformed = attempt(
        api, conn, document_id, malformed_payload(),
        {"class": "malformed_payload_control", "http": 400, "persists": False, "validation_status": None, "audit": None},
        body_limit=limit,
    )
    empty = attempt(
        api, conn, document_id, empty_sections_payload(),
        {"class": "empty_sections_control", "http": 200, "persists": True, "validation_status": "pass",
         "audit": "DOCUMENT_UPDATE|success"}, body_limit=limit,
    )
    legacy = attempt(
        api, conn, document_id, legacy_shape(pools.pick("pass", seed)["content"]),
        {"class": "legacy_shape_control", "http": 200, "persists": True, "validation_status": "pass",
         "audit": "DOCUMENT_UPDATE|success"}, body_limit=limit,
    )
    for record in (forged, malformed, empty, legacy):
        observations.append({"seed": seed, "attempt": "control", **record})
    event(
        "controls done", seed=seed, forged_refused=forged["matches"], malformed_ok=malformed["matches"],
        empty_sections_ontology_rows=empty["ontology_rows_committed"],
        legacy_shape_ontology_rows=legacy["ontology_rows_committed"],
        seconds=round(time.monotonic() - started, 1),
    )
    observations.append({
        "seed": seed, "attempt": "store_ready_after_outages", "class": "harness", "matches": store_ready,
        "http": None, "expected_http": None,
    })
    log.stage("teardown_fixture", seed=seed)
    teardown_fixture(admin, fixture)
    return observations


def main() -> int:
    return run_logged("ro4_validation_gate", _main)


def _main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--attempts", type=int, default=None, help="attempts per class per seed; fewer leaves the verdict pending")
    parser.add_argument("--class-count", type=int, default=None)
    sharding.add_arguments(parser)
    args = parser.parse_args()
    config = load_json_config("ro4_operations.yaml")
    table = load_json_config("ro4_decision_table.yaml")
    registered_attempts = int(config["gate"]["attempts_per_class_per_seed"])
    attempts = args.attempts or registered_attempts
    if attempts < 1:
        parser.error("--attempts must be positive")
    minimum = int(config["gate"]["minimum_attempts_per_class_over_all_seeds"])
    log = current()

    if args.merge_from:
        verify_ro4_config_hashes()
        shards = sharding.read_shards(args.merge_from, STUDY)
        sharding.merged_seeds(shards)
        observations = sharding.order_by_seed(
            [item for shard in shards for item in shard["data"]["observations"]], registered_seeds()
        )
        event("merging shards", shards=len(shards), observations=len(observations))
    else:
        require_ro4_environment()
        log.stage("loading_inputs")
        event("configuration", attempts_per_class_per_seed=attempts, registered=registered_attempts,
              minimum_per_class=minimum)

        population, source_oracle, catalogue = load_study_inputs(REPO_ROOT, PACKAGE_ROOT)
        all_seeds = registered_seeds()
        cases = build_registered_cases(population, all_seeds)
        chosen = sharding.select(all_seeds, args.seed_indexes)
        log.stage("logging_in")
        admin = Ro4ApiClient.from_environment(); admin.login_fixture_admin()
        api = Ro4ApiClient.from_environment(); api.login_fixture_user()
        observations = []
        with connection() as conn:
            assert_empty_evaluation_database(conn)
            shared = {
                "config": config, "table": table, "api": api, "admin": admin, "conn": conn,
                "population": population, "source_oracle": source_oracle, "catalogue": catalogue,
                "cases": cases, "class_count": args.class_count,
            }
            for position, seed in chosen:
                shared["position"], shared["total_seeds"] = position, len(all_seeds)
                observations.extend(run_seed(seed, attempts, shared))
                event("seed finished", seed=seed, seed_number=f"{position}/{len(all_seeds)}",
                      observations=len(observations))
            log.stage("resetting_documents")
            reset_ro4_documents(conn)
        if args.shard_out:
            sharding.write_shard(args.shard_out, STUDY, {"observations": observations}, seeds=[s for _, s in chosen])
            event("shard written", seeds=len(chosen), directory=args.shard_out)
            return 0
    return _aggregate(observations, table, minimum)


def _aggregate(observations: list[dict[str, Any]], table: Mapping[str, Any], minimum: int) -> int:
    graded = [item for item in observations if item["class"] != "harness"]
    mismatches = [item for item in graded if not item["matches"] and not item["class"].endswith("_control")]
    class_counts = Counter(item["class"] for item in graded if not item["class"].endswith("_control"))
    committed_bad = sum(bool(item.get("committed_error_or_incomplete")) for item in graded)
    forged_refused = all(item["matches"] for item in graded if item["class"] == "forged_verdict_control")
    malformed_ok = all(item["matches"] for item in graded if item["class"] == "malformed_payload_control")
    recovery_saves = [item for item in graded if item["class"] == RECOVERY_CONTROL]
    recovery_ok = all(item["matches"] for item in recovery_saves)
    registered_classes = [item["class"] for item in table["decisions"]]
    shortfall = {name: class_counts.get(name, 0) for name in registered_classes if class_counts.get(name, 0) < minimum}
    confusion: dict[str, dict[str, int]] = {}
    for item in graded:
        if item["class"].endswith("_control"):
            continue
        confusion.setdefault(item["class"], {}).setdefault(str(item["http"]), 0)
        confusion[item["class"]][str(item["http"])] += 1
    harness_failures = sum(not item["matches"] for item in observations if item["class"] == "harness")
    accuracy = (1 - len(mismatches) / max(1, sum(class_counts.values())))
    if committed_bad or mismatches or not forged_refused or not malformed_ok or not recovery_ok or harness_failures:
        verdict = "not_supported"
    elif shortfall:
        verdict = "pending"
    else:
        verdict = "supported"
    limitations = []
    if shortfall:
        limitations.append(f"Classes below the registered {minimum} attempts: {shortfall}")
    limitations.append(
        "The empty-sections and legacy-shape controls record the registered one-directional gate: "
        "both validate as pass and commit a version with no ontology rows. Each is judged on the version "
        "its own attempt committed."
    )
    write_ro4(
        "validation_gate.json",
        {"decision_table": table, "attempts": observations},
        {
            "attempts_per_class": dict(class_counts), "minimum_attempts_per_class": minimum,
            "decision_mismatches": len(mismatches), "decision_accuracy": accuracy,
            "committed_error_or_incomplete": committed_bad, "forged_verdict_refused": forged_refused,
            "malformed_payload_returns_400_without_audit": malformed_ok, "confusion_matrix": confusion,
            "post_outage_recovery_saves": len(recovery_saves),
            "post_outage_recovery_saves_succeeded": sum(item["matches"] for item in recovery_saves),
            "empty_sections_committed_with_zero_ontology_rows": sum(
                item.get("ontology_rows_committed") == 0 for item in graded if item["class"] == "empty_sections_control"
            ),
            "legacy_shape_committed_with_zero_ontology_rows": sum(
                item.get("ontology_rows_committed") == 0 for item in graded if item["class"] == "legacy_shape_control"
            ),
            "harness_failures": harness_failures,
        },
        verdict, limitations,
    )
    event("done", attempts=sum(class_counts.values()), mismatches=len(mismatches), verdict=verdict)
    return 1 if verdict == "not_supported" else 0


if __name__ == "__main__":
    raise SystemExit(main())
