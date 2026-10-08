#!/usr/bin/env python3
"""RO4 command-sequence property test against an independent model.

For each of the ten registered seeds this study installs a store fixture, builds
payload pools by construction from the RO3 generator, and runs a generated
sequence of operations (create, save pass, save warning, attempt an error save,
attempt a save with the store stopped, attempt a malformed or legacy-shaped
payload, force a database constraint failure, archive, retrieve a version,
re-install the template, log out and in, and -- against a multi-worker backend --
a concurrent save pair). A model of the expected state is kept beside the system
and never read from it. After every operation the direct database reader takes a
snapshot of the affected document and all fourteen invariants are evaluated.

The expected effect of every operation is registered before the sequence runs, in
a manifest whose SHA-256 is written to the evidence and to every row of
``invariants.csv``. A failing sequence is reduced by re-execution against a fresh
document, and the reduced sequence is stored with the evidence.

Per-step snapshots go to ``artifacts/steps/<seed>.jsonl.gz`` so ``ro4_invariants.py``
can re-evaluate every step offline; the step files are hashed in the evidence.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import random
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Mapping

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
REPO_ROOT = EVALUATION_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.evidence import sha256_file, write_text_atomic
from validation.common import sharding
from validation.common.ro1 import build_registered_cases
from validation.common.ro4 import (
    OUTPUT_ROOT, Ro4ApiClient, await_store_ready, backend_worker_configuration, graphdb_unavailable,
    load_json_config, registered_seeds, require_ro4_environment, verify_ro4_config_hashes, write_ro4,
)
from validation.common.ro4_db import (
    assert_empty_evaluation_database, audit_rows, connection, document_snapshot, global_row_counts,
    orphan_rows, reset_ro4_documents,
)
from validation.common.ro4_log import Every, current, eta_text, event, run_logged
from validation.common.ro4_fixture import (
    duplicate_class_payload, install_fixture, legacy_shape, load_study_inputs,
    malformed_payload, reinstall_template, teardown_fixture,
)
from validation.common.ro4_model import (
    INVARIANT_IDS, EventCounter, ModelState, Operation, audit_probe_result, compare_views, evaluate_invariants,
    generate_operation, generator_weights, recovered_view, sequence_is_valid, shrink_sequence,
    stored_view,
)

STUDY = "ro4_state_machine"
STEP_DIRECTORY = OUTPUT_ROOT / "artifacts" / "steps"
TENANT_PROBES = ("versions", "latest", "document", "export")
SLOW_STEP_SECONDS = 30.0
PROGRESS_SECONDS = 60.0
CLAIM_INVARIANTS = tuple(f"I{n:02d}" for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 11))


def manifest_digest(seed: int, steps: int, config: Mapping[str, Any], flags: Mapping[str, bool]) -> str:
    """Hash what is fixed before the sequence runs: the seed, the length and the weights."""
    payload = json.dumps(
        {
            "seed": seed, "steps": steps,
            "operations": [(item["name"], item["weight"]) for item in config["operations"]],
            "flags": dict(flags),
            "expected_effects": EXPECTED_EFFECTS,
        },
        sort_keys=True,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


# The registered expected effect of each operation (the model rows of plan 9.5).
EXPECTED_EFFECTS: dict[str, dict[str, Any]] = {
    "create_document": {"http": [200], "model": "one document, one 1.0 version, not_validated"},
    "save_pass": {"http": [200], "model": "version appended, status pass"},
    "save_warning": {"http": [200], "model": "version appended, status warning"},
    "attempt_error": {"http": [422], "model": "no change; one DOCUMENT_SAVE_REJECTED row"},
    "attempt_unavailable": {"http": [503], "model": "no change; one DOCUMENT_SAVE_REJECTED row"},
    "attempt_malformed": {"http": [400], "model": "no change; no audit row"},
    "attempt_legacy": {"http": [200], "model": "version appended with zero ontology rows"},
    "force_constraint_failure": {"http": [500], "model": "no change; one DOCUMENT_UPDATE error row"},
    "concurrent_pair": {"http": [200, 500], "model": "versions appended equal the number of 200 responses"},
    "archive": {"http": [200], "model": "document archived; versions unreachable through the API"},
    "retrieve_version": {"http": [200], "model": "no change; content compared with the model"},
    # No document-API call is made, so there is no status to register; the effect is judged by the invariants.
    "replace_template": {"http": [], "model": "template installed again; no document effect"},
    "relogin": {"http": [200], "model": "no change; the version listing after the login answers 200; chain and audit unaffected"},
}


class SeedRun:
    """One seed's sequence against the live application."""

    def __init__(
        self, seed: int, steps: int, config: Mapping[str, Any], fixture: Any, flags: Mapping[str, bool],
        api: Ro4ApiClient, other: Ro4ApiClient, admin: Ro4ApiClient, conn: Any,
    ) -> None:
        self.seed = seed
        self.steps = steps
        self.config = config
        self.fixture = fixture
        self.flags = dict(flags)
        self.api, self.other, self.admin, self.conn = api, other, admin, conn
        self.model = ModelState()
        self.weights = generator_weights(config["operations"])
        self.cap = int(config["sequence"]["documents_in_flight"])
        self.write_probe_every = int(config["sequence"]["tenant_write_probe_every"])
        self.audit_probe_every = int(config["sequence"].get("audit_probe_every", 0))
        self.events = EventCounter()
        self.audit_totals: dict[str, int] = {
            "probes": 0, "database_rows": 0, "null_user_id_rows": 0, "admin_visible": 0, "owner_visible": 0,
            "other_visible": 0, "owner_hidden": 0, "owner_hidden_beyond_null_user": 0, "admin_missing": 0,
            "unreadable": 0,
        }
        self.slow_operations: list[dict[str, Any]] = []
        self.counts: dict[str, int] = {item["name"]: 0 for item in config["operations"]}
        self.unexpected: list[dict[str, Any]] = []
        self.violations: list[dict[str, Any]] = []
        self.first_violation: dict[str, int] = {}
        self.checked: dict[str, int] = {name: 0 for name in INVARIANT_IDS}
        self.violated: dict[str, int] = {name: 0 for name in INVARIANT_IDS}
        self.observed_counts: dict[str, int] = {name: 0 for name in INVARIANT_IDS}
        self.records: list[dict[str, Any]] = []
        self.name_counter = 0
        self.ties = 0

    # ----- helpers ---------------------------------------------------------

    def _name(self, prefix: str) -> str:
        """A document name no earlier run or replay of this seed can have used."""
        self.name_counter += 1
        return f"RO4-{self.seed}-{prefix}-{self.name_counter}-{uuid.uuid4().hex[:8]}"

    def _active(self, op: Operation) -> str:
        active = self.model.active_ids()
        return active[op.doc_pick % len(active)]

    def _probe_tenant(self, document_id: str, step: int) -> list[int]:
        """Ask for the document as the other tenant; every answer must be a refusal."""
        kind = TENANT_PROBES[step % len(TENANT_PROBES)]
        if kind == "versions":
            statuses = [self.other.observe_versions(document_id)["status_code"]]
        elif kind == "latest":
            statuses = [self.other.observe_latest(document_id)["status_code"]]
        elif kind == "document":
            statuses = [self.other.observe_document(document_id)["status_code"]]
        else:
            statuses = [self.other.observe_export(document_id)["status_code"]]
        if self.write_probe_every and step % self.write_probe_every == 0:
            statuses.append(self.other.observe_save(document_id, {"sections": []})["status_code"])
        return statuses

    def _probe_audit(self, document_id: str) -> dict[str, Any]:
        """List this document's audit rows as the administrator, the owner and the other tenant.

        The audit rows themselves are read from the table; this asks what the
        list endpoint shows each caller, so the inner-join scoping of fact 13 is
        exercised rather than assumed, and the rows a standard user cannot see
        (a NULL ``user_id`` matches no company) are counted.
        """
        result = audit_probe_result(
            audit_rows(self.conn, document_id),
            self.admin.observe_audit(document_id), self.api.observe_audit(document_id),
            self.other.observe_audit(document_id),
        )
        self.audit_totals["probes"] += 1
        for key in self.audit_totals:
            if key in {"probes", "unreadable"}:
                continue
            self.audit_totals[key] += int(result.get(key) or 0)
        self.audit_totals["unreadable"] += len(result["unreadable"])
        return result

    def await_store_ready(self) -> bool:
        return await_store_ready(self.api, self.fixture.pools.pick("pass", 0)["content"])

    def _commit_from(self, document_id: str, kind: str, status: str, content: Mapping[str, Any], body: Any) -> dict[str, Any]:
        history_id = body.get("document_history_id") if isinstance(body, dict) else None
        # The model expects the status the payload was built for. The status the
        # application reports is compared against it, not copied into it.
        intended = "warning" if kind == "warning" else "pass"
        version = self.model.commit(document_id, kind, intended, content, history_id)
        if status != intended:
            self.unexpected.append({"op": kind, "reported_status": status, "expected_status": intended})
        recovery = None
        if history_id:
            fetched = self.api.observe_version(document_id, history_id)
            if fetched["status_code"] == 200 and isinstance(fetched["body"], dict):
                recovered = recovered_view(fetched["body"].get("content_json") or {})
                recovery = compare_views(version.view, recovered)
        return {"recovery": recovery, "version_number": version.number}

    # ----- one operation ---------------------------------------------------

    def execute(self, op: Operation, step: int) -> dict[str, Any]:
        name = op.name
        context: dict[str, Any] = {"op": name}
        http: list[int] = []
        document_id = ""
        before = global_row_counts(self.conn)
        pools = self.fixture.pools
        if name == "create_document":
            created = self.api.create_document(self._name("doc"))
            document_id = str(created["document_id"])
            self.model.create_document(document_id, created.get("document_name", ""))
            http = [200]
        elif name == "replace_template":
            started = time.monotonic()
            event("template reinstall started", seed=self.seed, step=step)
            reinstall_template(self.admin, self.fixture)
            event("template reinstall finished", seed=self.seed, step=step,
                  seconds=round(time.monotonic() - started, 1))
            document_id = self.model.active_ids()[0] if self.model.active_ids() else ""
        elif name == "relogin":
            self.api.login_fixture_user()
            document_id = self.model.active_ids()[0] if self.model.active_ids() else ""
            if document_id:
                listing = self.api.observe_versions(document_id)
                http = [listing["status_code"]]
        else:
            document_id = self._active(op)
            context.update(self._run_document_operation(op, document_id, http, before))
        after = global_row_counts(self.conn)
        context["before_totals"], context["after_totals"] = before, after
        expected = EXPECTED_EFFECTS[name]["http"]
        if expected and http and not (
            set(http) <= set(expected) and (name != "concurrent_pair" or 200 in http)
        ):
            self.unexpected.append({"step": step, "op": name, "http": http, "expected": expected})
        context["http"] = http
        return {"document_id": document_id, "context": context}

    def _run_document_operation(self, op: Operation, document_id: str, http: list[int], before: dict[str, int]) -> dict[str, Any]:
        name, pools = op.name, self.fixture.pools
        extra: dict[str, Any] = {}
        if name in {"save_pass", "save_warning"}:
            kind = "pass" if name == "save_pass" else "warning"
            item = pools.pick(kind, op.payload_pick)
            result = self.api.observe_save(document_id, item["content"])
            http.append(result["status_code"])
            if result["status_code"] == 200:
                body = result["body"]
                status = str(body.get("validation_status", kind)) if isinstance(body, dict) else kind
                extra.update(self._commit_from(document_id, kind, status, item["content"], body))
        elif name == "attempt_error":
            item = pools.pick("error", op.payload_pick)
            result = self.api.observe_save(document_id, item["content"])
            http.append(result["status_code"])
            if result["status_code"] == 422:
                self.model.reject(document_id)
            extra["refusal"] = True
        elif name == "attempt_malformed":
            result = self.api.observe_save(document_id, malformed_payload())
            http.append(result["status_code"])
            extra["refusal"] = True
        elif name == "attempt_legacy":
            item = pools.pick("pass", op.payload_pick)
            content = legacy_shape(item["content"])
            result = self.api.observe_save(document_id, content)
            http.append(result["status_code"])
            if result["status_code"] == 200:
                extra.update(self._commit_from(document_id, "legacy", "pass", content, result["body"]))
        elif name == "force_constraint_failure":
            item = pools.pick("pass", op.payload_pick)
            result = self.api.observe_save(document_id, duplicate_class_payload(item))
            http.append(result["status_code"])
            if result["status_code"] == 500:
                self.model.fail(document_id)
            extra["refusal"] = True
        elif name == "attempt_unavailable":
            item = pools.pick("pass", op.payload_pick)
            with graphdb_unavailable():
                result = self.api.observe_save(document_id, item["content"])
            self.await_store_ready()
            http.append(result["status_code"])
            if result["status_code"] == 503:
                self.model.reject(document_id)
            extra["refusal"] = True
        elif name == "concurrent_pair":
            item = pools.pick("pass", op.payload_pick)
            barrier = threading.Barrier(2)

            def send(_: int) -> dict[str, Any]:
                client = Ro4ApiClient.from_environment()
                client.login_fixture_user()
                barrier.wait(timeout=30)
                return client.observe_save(document_id, item["content"])

            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(send, (0, 1)))
            http.extend(result["status_code"] for result in results)
            winners = sorted(
                (r["body"] for r in results if r["status_code"] == 200 and isinstance(r["body"], dict)),
                key=lambda body: str(body.get("version", "")),
            )
            for body in winners:
                extra.update(self._commit_from(document_id, "pass", str(body.get("validation_status", "pass")), item["content"], body))
            for result in results:
                if result["status_code"] == 500:
                    self.model.fail(document_id)
        elif name == "archive":
            result = self.api.observe_archive(document_id)
            http.append(result["status_code"])
            if result["status_code"] == 200:
                self.model.archive(document_id)
                follow = self.api.observe_versions(document_id)
                extra["archived_now"] = True
                extra["unreachable_after_archive"] = follow["status_code"] == 404
        elif name == "retrieve_version":
            document = self.model.documents[document_id]
            target = document.versions[op.payload_pick % len(document.versions)]
            listing = self.api.observe_versions(document_id)
            http.append(listing["status_code"])
            if target.history_id:
                fetched = self.api.observe_version(document_id, target.history_id)
                http.append(fetched["status_code"])
                if fetched["status_code"] == 200 and isinstance(fetched["body"], dict):
                    extra["recovery"] = compare_views(
                        target.view, recovered_view(fetched["body"].get("content_json") or {})
                    )
        return extra

    # ----- one step: execute, snapshot, evaluate ----------------------------

    def step(self, op: Operation, step: int) -> dict[str, Any]:
        started = time.monotonic()
        outcome = self.execute(op, step)
        document_id = outcome["document_id"]
        context = outcome["context"]
        record: dict[str, Any] = {
            "seed": self.seed, "step": step, "operation": op.as_dict(),
            "document_id": document_id, "context": context,
        }
        if document_id and document_id in self.model.documents:
            context["tenant_probe"] = self._probe_tenant(document_id, step)
            if self.audit_probe_every and step % self.audit_probe_every == 0:
                context["audit_probe"] = self._probe_audit(document_id)
            snapshot = document_snapshot(self.conn, document_id)
            self.ties += int(snapshot.get("timestamp_ties", 0))
            expected = self.model.expected_record(document_id)
            results = evaluate_invariants(expected, snapshot, context)
            record.update({"expected": expected, "snapshot": snapshot, "invariants": results})
            for invariant, result in results.items():
                self.checked[invariant] += int(result["checked"])
                self.violated[invariant] += int(result["violated"])
                self.observed_counts[invariant] += self.events.observe(document_id, invariant, result["count"])
                if result["violated"]:
                    self.first_violation.setdefault(invariant, step)
                    self.violations.append({"step": step, "invariant": invariant, "detail": result["detail"]})
        self.counts[op.name] += 1
        took = time.monotonic() - started
        if took > SLOW_STEP_SECONDS:
            event("slow step", seed=self.seed, step=step, operation=op.name, seconds=round(took, 1))
            self.slow_operations.append({"step": step, "operation": op.name, "seconds": round(took, 1)})
        return record


def reduce_failure(run: SeedRun, ops: list[Operation], invariant: str, config: Mapping[str, Any]) -> dict[str, Any]:
    """Replay candidate sequences against a fresh document set and keep a reduced failure.

    ``ops`` is already restricted to the steps that acted on the failing document,
    so a candidate is a few hundred steps at most and the re-execution budget buys
    something.
    """
    budget = int(config["sequence"]["shrink_evaluation_budget"])

    def replay(candidate: list[Operation]) -> bool:
        probe = SeedRun(run.seed, len(candidate), config, run.fixture, run.flags, run.api, run.other, run.admin, run.conn)
        probe.audit_probe_every = 0
        for index, op in enumerate(candidate):
            record = probe.step(op, index)
            if record.get("invariants", {}).get(invariant, {}).get("violated"):
                return True
        return False

    reduced, stats = shrink_sequence(
        ops, replay, lambda seq: sequence_is_valid(seq, run.flags, run.cap), budget=budget
    )
    return {"invariant": invariant, "sequence": [op.as_dict() for op in reduced], **stats}


def metamorphic_relations(run: SeedRun) -> list[dict[str, Any]]:
    """Three relations over saved content, archive and seed replay."""
    results = []
    item = run.fixture.pools.pick("pass", run.seed)
    first_id = str(run.api.create_document(run._name("meta-twice"))["document_id"])
    one = run.api.observe_save(first_id, item["content"])
    two = run.api.observe_save(first_id, item["content"])
    views = []
    for outcome in (one, two):
        body = outcome["body"] if isinstance(outcome["body"], dict) else {}
        fetched = run.api.observe_version(first_id, str(body.get("document_history_id", "")))
        views.append(recovered_view((fetched["body"] or {}).get("content_json") or {}) if fetched["status_code"] == 200 else None)
    results.append({
        "relation": "saving_the_same_content_twice_gives_two_equal_versions",
        "holds": one["status_code"] == 200 and two["status_code"] == 200 and views[0] is not None
        and compare_views(views[0], views[1])["equal"],
    })
    archive_id = str(run.api.create_document(run._name("meta-archive"))["document_id"])
    run.api.observe_save(archive_id, item["content"])
    before = document_snapshot(run.conn, archive_id)
    run.api.observe_archive(archive_id)
    after = document_snapshot(run.conn, archive_id)
    results.append({
        "relation": "archiving_leaves_the_stored_rows_unchanged",
        "holds": before["history"] == after["history"] and after["document"]["status"] == "archived",
    })
    return results


def replay_signature(run: SeedRun, steps: int, rng_seed: int) -> list[Any]:
    """Run the first ``steps`` operations on fresh documents and return the chain shape."""
    rng = random.Random(rng_seed)
    model_active = 0
    ops: list[Operation] = []
    for _ in range(steps):
        op = generate_operation(rng, model_active, run.weights, run.flags, run.cap)
        ops.append(op)
        model_active += 1 if op.name == "create_document" else -1 if op.name == "archive" else 0
    probe = SeedRun(run.seed, steps, run.config, run.fixture, run.flags, run.api, run.other, run.admin, run.conn)
    probe.audit_probe_every = 0
    for index, op in enumerate(ops):
        probe.step(op, index)
        if (index + 1) % 100 == 0:
            event("replay progress", seed=run.seed, step=f"{index + 1}/{steps}")
    shape = []
    for document_id in probe.model.documents:
        snapshot = document_snapshot(run.conn, document_id)
        shape.append([(row["version"], row["status"], row["ontology_rows"]) for row in snapshot["history"]])
    return shape


def wrong_tenant_control(run: SeedRun) -> dict[str, Any]:
    """Read one document as the wrong tenant on every version endpoint, directly."""
    document_id = str(run.api.create_document(run._name("meta-tenant"))["document_id"])
    saved = run.api.observe_save(document_id, run.fixture.pools.pick("pass", 0)["content"])
    history_id = str((saved["body"] or {}).get("document_history_id", "latest"))
    statuses = {
        "versions": run.other.observe_versions(document_id)["status_code"],
        "latest": run.other.observe_latest(document_id)["status_code"],
        "version": run.other.observe_version(document_id, history_id)["status_code"],
        "export": run.other.observe_export(document_id)["status_code"],
        "document": run.other.observe_document(document_id)["status_code"],
        "archive": run.other.observe_archive(document_id)["status_code"],
    }
    still_active = run.api.observe_document(document_id)["status_code"] == 200
    return {
        "statuses": statuses,
        "document_still_active": still_active,
        "isolated": all(code in (403, 404) for code in statuses.values()) and still_active,
        "scope_note": (
            "Isolation is reported for the document and version endpoints exercised. The comparison "
            "routes are open to every standard user by design and are evaluated in RO5."
        ),
    }


def run_seed(seed: int, steps: int, args: argparse.Namespace, shared: Mapping[str, Any]) -> dict[str, Any]:
    config = shared["config"]
    flags = shared["flags"]
    admin, api, other, conn = shared["admin"], shared["api"], shared["other"], shared["conn"]
    log = current()
    log.stage("install_fixture", seed=seed, seed_number=f"{shared['position']}/{shared['total_seeds']}")
    reset_ro4_documents(conn)
    fixture_started = time.monotonic()
    fixture = install_fixture(
        admin, api, seed, config=config, population=shared["population"],
        source_oracle=shared["source_oracle"], catalogue=shared["catalogue"],
        all_cases=shared["cases"], class_count=args.class_count,
    )
    event(
        "fixture installed", seed=seed, classes=len(fixture.cases), pools=fixture.pools.sizes(),
        self_check_faults=len(fixture.self_check_faults), seconds=round(time.monotonic() - fixture_started, 1),
    )
    run = SeedRun(seed, steps, config, fixture, flags, api, other, admin, conn)
    rng = random.Random(seed)
    manifest = manifest_digest(seed, steps, config, flags)
    ops: list[Operation] = []
    active = 0
    step_file = STEP_DIRECTORY / f"{seed}.jsonl.gz"
    step_file.parent.mkdir(parents=True, exist_ok=True)
    reductions: list[dict[str, Any]] = []
    step_documents: list[str] = []
    started = time.monotonic()
    log.stage("sequence", seed=seed, step=f"0/{steps}")
    ticker = Every(PROGRESS_SECONDS)
    with gzip.open(step_file, "wt", encoding="utf-8") as handle:
        for step in range(steps):
            op = generate_operation(rng, active, run.weights, flags, run.cap)
            active += 1 if op.name == "create_document" else -1 if op.name == "archive" else 0
            ops.append(op)
            record = run.step(op, step)
            step_documents.append(record["document_id"])
            handle.write(json.dumps(record, sort_keys=True, default=str) + "\n")
            for invariant, result in record.get("invariants", {}).items():
                if result["violated"] and invariant in CLAIM_INVARIANTS \
                        and not any(r["invariant"] == invariant for r in reductions) and len(reductions) < 3:
                    failing = [o for o, d in zip(ops, step_documents) if d == record["document_id"]]
                    reductions.append(reduce_failure(run, failing, invariant, config))
            log.progress(seed=seed, step=f"{step + 1}/{steps}", violations=len(run.violations),
                         unexpected=len(run.unexpected), last_operation=op.name)
            if ticker.due() or (step + 1) % 100 == 0 or step + 1 == steps:
                event(
                    "progress", seed=seed, step=f"{step + 1}/{steps}", violations=len(run.violations),
                    unexpected=len(run.unexpected), last_operation=op.name,
                    eta=eta_text(step + 1, steps, started),
                )
    log.stage("metamorphic_relations", seed=seed)
    relations = metamorphic_relations(run)
    prefix = int(config["sequence"]["replay_prefix_steps"])
    if steps >= prefix:
        log.stage("seed_replay", seed=seed, prefix_steps=prefix)
        first = replay_signature(run, prefix, seed)
        reset_ro4_documents(conn)
        second = replay_signature(run, prefix, seed)
        relations.append({"relation": "same_seed_replayed_gives_the_same_chain_shape", "holds": first == second})
    log.stage("wrong_tenant_control", seed=seed)
    control = wrong_tenant_control(run)
    orphans = orphan_rows(conn)
    log.stage("teardown_fixture", seed=seed)
    teardown_fixture(admin, fixture)
    scale = steps / int(config["sequence"]["steps_per_seed"])
    floors = {}
    for item in config["operations"]:
        applicable = not (
            ("multi_worker" in item["requires"] and not flags.get("multi_worker"))
            or ("graphdb_control" in item["requires"] and not flags.get("graphdb_control"))
        )
        floor = int(item["floor"] * min(1.0, scale))
        floors[item["name"]] = {
            "count": run.counts[item["name"]], "floor": floor, "applicable": applicable,
            "met": (run.counts[item["name"]] >= floor) if applicable else None,
            "not_applicable_because": [] if applicable else [
                need for need in ("multi_worker", "graphdb_control")
                if need in item["requires"] and not flags.get(need)
            ],
        }
    event(
        "seed finished", seed=seed, steps=steps, violations=len(run.violations),
        unexpected=len(run.unexpected), seconds=round(time.monotonic() - started, 1),
    )
    return {
        "seed": seed, "steps": steps, "manifest_sha256": manifest,
        "fixture": fixture.summary(), "operation_counts": run.counts, "floors": floors,
        "invariants": {
            name: {
                "checked": run.checked[name], "violated": run.violated[name],
                "observed": run.observed_counts[name], "first_violation_step": run.first_violation.get(name),
            } for name in INVARIANT_IDS
        },
        "unexpected_outcomes": run.unexpected[:200],
        "unexpected_outcome_count": len(run.unexpected),
        "reduced_counterexamples": reductions,
        "metamorphic": relations,
        "tenant_isolation_control": control,
        "audit_api": dict(run.audit_totals),
        "slow_operations": run.slow_operations[:50],
        "orphan_rows_at_end": orphans,
        "timestamp_ties": run.ties,
        "generator": {
            "self_check_faults": fixture.self_check_faults,
            "construction_faults": fixture.pools.generator_faults,
        },
        "step_file": str(step_file.relative_to(OUTPUT_ROOT)),
        "step_file_sha256": sha256_file(step_file),
        "elapsed_seconds": round(time.monotonic() - started, 1),
    }


def main() -> int:
    return run_logged("ro4_state_machine", _main)


def _main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=None, help="shorten the run; the verdict stays pending")
    parser.add_argument("--class-count", type=int, default=None)
    sharding.add_arguments(parser)
    args = parser.parse_args()
    config = load_json_config("ro4_operations.yaml")
    registered_steps = int(config["sequence"]["steps_per_seed"])
    steps = args.steps or registered_steps
    if steps < 1:
        parser.error("--steps must be positive")
    log = current()

    if args.merge_from:
        verify_ro4_config_hashes()
        shards = sharding.read_shards(args.merge_from, STUDY)
        sharding.merged_seeds(shards)
        runs = sharding.order_by_seed(
            [run for shard in shards for run in shard["data"]["runs"]], registered_seeds()
        )
        backend = shards[0]["data"]["backend"]
        event("merging shards", shards=len(shards), seeds=len(runs))
    else:
        require_ro4_environment()
        workers = int(os.environ.get("ARROWMAPPER_RO4_BACKEND_WORKERS", "1"))
        flags = {"multi_worker": workers > 1, "graphdb_control": True}
        log.stage("loading_inputs")
        event("configuration", steps_per_seed=steps, registered_steps=registered_steps, workers=workers,
              audit_probe_every=config["sequence"].get("audit_probe_every", 0))

        population, source_oracle, catalogue = load_study_inputs(REPO_ROOT, PACKAGE_ROOT)
        all_seeds = registered_seeds()
        cases = build_registered_cases(population, all_seeds)
        chosen = sharding.select(all_seeds, args.seed_indexes)
        log.stage("logging_in")
        admin = Ro4ApiClient.from_environment(); admin.login_fixture_admin()
        api = Ro4ApiClient.from_environment(); api.login_fixture_user()
        other = Ro4ApiClient.from_environment(); other.login_fixture_company("Company B", "user")
        runs: list[dict[str, Any]] = []
        with connection() as conn:
            assert_empty_evaluation_database(conn)
            shared = {
                "config": config, "flags": flags, "admin": admin, "api": api, "other": other, "conn": conn,
                "population": population, "source_oracle": source_oracle, "catalogue": catalogue, "cases": cases,
            }
            try:
                for position, seed in chosen:
                    shared["position"], shared["total_seeds"] = position, len(all_seeds)
                    runs.append(run_seed(seed, steps, args, shared))
            finally:
                # A crashed run must not leave its documents behind: the studies after it start from an empty store.
                try:
                    conn.rollback()
                    reset_ro4_documents(conn)
                except Exception as error:  # noqa: BLE001 - the original failure is the one to report
                    event("could not clear the documents after the run", error=error)
        backend = backend_worker_configuration()
        if args.shard_out:
            sharding.write_shard(args.shard_out, STUDY, {"runs": runs, "backend": backend}, seeds=[r["seed"] for r in runs])
            event("shard written", seeds=len(runs), directory=args.shard_out)
            return 0
    return _aggregate(runs, backend, steps, registered_steps, config)


def _aggregate(
    runs: list[dict[str, Any]], backend: Mapping[str, Any], steps: int, registered_steps: int,
    config: Mapping[str, Any],
) -> int:
    transitions = sum(run["steps"] for run in runs)
    seeds_run = [run["seed"] for run in runs]
    partial_seeds = not sharding.is_complete(seeds_run, registered_seeds())
    shortened = steps < registered_steps or partial_seeds
    floors_missed = [
        f"{run['seed']}:{name}" for run in runs for name, item in run["floors"].items() if item["met"] is False
    ]
    violations = sum(run["invariants"][name]["violated"] for run in runs for name in CLAIM_INVARIANTS)
    generator_faults = sum(len(run["generator"]["self_check_faults"]) for run in runs)
    metamorphic_failed = sum(not item["holds"] for run in runs for item in run["metamorphic"])
    isolation_failed = sum(not run["tenant_isolation_control"]["isolated"] for run in runs)
    audit_api = {key: sum(run["audit_api"][key] for run in runs) for key in runs[0]["audit_api"]} if runs else {}
    if violations or metamorphic_failed or isolation_failed or any(run["orphan_rows_at_end"] for run in runs):
        verdict = "not_supported"
    elif shortened or floors_missed:
        verdict = "pending"
    else:
        verdict = "supported"
    not_applicable = sorted({
        name for run in runs for name, item in run["floors"].items() if not item["applicable"]
    })
    limitations = []
    if steps < registered_steps:
        limitations.append(f"Shortened run: {steps} steps per seed instead of {registered_steps}.")
    if partial_seeds:
        limitations.append(f"Partial run: {len(runs)} of {len(registered_seeds())} registered seeds.")
    if floors_missed:
        limitations.append(f"Operation floors missed: {floors_missed[:10]}")
    if not_applicable:
        limitations.append(
            f"Floors not applicable to this run, so neither met nor missed: {not_applicable}. "
            "The registered applicability rule waives a floor only when its operation needs a worker "
            "configuration or store control the run does not have (multi_worker, graphdb_control); "
            "the concurrent pair is exercised by ro4_concurrent_save.py."
        )
    limitations.append(
        f"The sequence uses {len(runs[0]['fixture']['classes']) if runs else 0} PCA RDL classes per seed "
        f"(a fixed stride of {config['class_selection']['stride']} through the seed's cases), not the "
        "234-class population of RO1 to RO3: the study trades class breadth for sequence length."
    )
    if audit_api.get("owner_hidden_beyond_null_user") or audit_api.get("admin_missing") or audit_api.get("unreadable"):
        limitations.append(
            f"The audit list endpoint showed fewer rows than the table holds beyond the NULL-user_id blind "
            f"spot: {audit_api}."
        )
    write_ro4(
        "state_machine_runs.json",
        {"runs": runs, "backend": dict(backend)},
        {
            "transitions": transitions, "seeds": len(runs), "steps_per_seed": steps,
            "registered_steps_per_seed": registered_steps, "shortened": shortened,
            "invariant_violations_1_to_11": violations, "unexpected_outcomes": sum(r["unexpected_outcome_count"] for r in runs),
            "generator_self_check_faults": generator_faults, "metamorphic_failures": metamorphic_failed,
            "tenant_isolation_control_failures": isolation_failed, "floors_missed": floors_missed,
            "floors_not_applicable": not_applicable,
            "class_coverage": {
                "classes_per_seed": len(runs[0]["fixture"]["classes"]) if runs else 0,
                "stride": int(config["class_selection"]["stride"]),
                "registered_population": 234,
            },
            "audit_api": audit_api,
            "operation_counts": {
                item["name"]: sum(run["operation_counts"][item["name"]] for run in runs)
                for item in config["operations"]
            },
        },
        verdict, limitations,
    )
    event("done", transitions=transitions, violations=violations, verdict=verdict)
    return 1 if verdict == "not_supported" else 0


if __name__ == "__main__":
    raise SystemExit(main())
