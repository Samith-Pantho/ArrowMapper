"""Unit tests for the RO4 model, database reader, studies and verdict logic.

Nothing here needs a stack. The state-machine tests run the real step logic
against a small in-memory simulation of the application, so a faithful simulation
must leave every invariant satisfied and each injected defect must be caught.
"""

from __future__ import annotations

import contextlib
import gzip
import json
import os
import random
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from validation.common import ro4, ro4_db, ro4_fixture, ro4_log
from validation.common.ro4_model import (
    AUDIT_CREATE, AUDIT_DELETE, AUDIT_ERROR, AUDIT_REJECTED, AUDIT_SUCCESS, INVARIANT_IDS, STATE_COUNTED,
    EventCounter, ModelState, Operation, audit_probe_result, check_chain, compare_views, evaluate_invariants,
    expected_gate_http, generate_operation, generator_weights, operation_available, recovered_view,
    sequence_is_valid, shrink_sequence, snapshot_totals, stored_view,
)

CONFIG = ro4.load_json_config("ro4_operations.yaml")
ro4_log.FALLBACK_ECHO = False      # the studies log to the console when no study log is open


def section(class_uri="urn:class:1", label="Pump", rows=2, activities=1, **extra):
    return {
        "id": f"s-{class_uri}",
        "pcaClass": {"pcaUri": class_uri, "pcaName": label, "classUri": class_uri, "classLabel": label, **extra},
        "qualities": [
            {"id": f"q{i}", "pcaName": f"Quality {i}", "pcaUri": f"urn:q:{i}", "uom": f"urn:u:{i}",
             "internalName": f"Company {i}", "internalUri": f"urn:c:q{i}", "internalUnit": "bar", "dataType": "xsd:decimal"}
            for i in range(rows)
        ],
        "activities": [
            {"id": f"a{i}", "pcaName": f"Activity {i}", "pcaUri": f"urn:a:{i}",
             "internalName": f"Company act {i}", "internalUri": f"urn:c:a{i}", "returnType": "xsd:boolean"}
            for i in range(activities)
        ],
    }


def rebuild(view):
    """The application's canonical form for a stored view (the inverse of recovered_view)."""
    data = []
    for item in view["classes"]:
        qualities = []
        for row in item["qualities"]:
            company = [{
                "company_mapping_quality_name": row["internal_name"],
                "company_mapping_quality_uri": row["internal_uri"],
                "company_mapping_quality_unit": row["internal_unit"],
                "company_mapping_quality_data_type": row["data_type"],
            }] if row["internal_name"] else []
            qualities.append({
                "pca_rdl_quality_name": row["pca_name"], "pca_rdl_quality_uri": row["pca_uri"],
                "unit": row["unit"], "company_mapping_quality": company,
            })
        activities = []
        for row in item["activities"]:
            company = [{
                "company_mapping_potential_name": row["internal_name"],
                "company_mapping_potential_uri": row["internal_uri"],
                "company_mapping_potential_return_type": row["return_type"],
            }] if row["internal_name"] else []
            activities.append({
                "pca_rdl_function_name": row["pca_name"], "pca_rdl_function_uri": row["pca_uri"],
                "company_mapping_potential": company,
            })
        data.append({
            "PCA_RDL_Class": item["class_label"], "PCA_RDL_Class_URI": item["class_uri"],
            "Mapped_Data": {"Quality": qualities, "Activities": activities},
        })
    return {"Ontologydata": data}


class ViewTests(unittest.TestCase):
    def test_legacy_shape_stores_nothing_and_full_shape_stores_rows(self) -> None:
        full = {"sections": [section()]}
        legacy = ro4_fixture.legacy_shape(full)
        self.assertEqual(len(stored_view(full)["classes"]), 1)
        self.assertEqual(stored_view(legacy), {"classes": []})

    def test_a_custom_row_is_stored_with_a_dash_and_no_uri(self) -> None:
        content = {"sections": [section(rows=0, activities=0)]}
        content["sections"][0]["qualities"].append(
            {"id": "c", "pcaName": "Mine", "pcaUri": "", "internalName": "Own", "internalUri": "urn:own"}
        )
        row = stored_view(content)["classes"][0]["qualities"][0]
        self.assertEqual((row["pca_name"], row["pca_uri"]), ("-", None))

    def test_company_fields_of_an_unnamed_row_are_dropped(self) -> None:
        content = {"sections": [section(rows=1, activities=0)]}
        content["sections"][0]["qualities"][0]["internalName"] = ""
        row = stored_view(content)["classes"][0]["qualities"][0]
        self.assertIsNone(row["internal_uri"])
        self.assertIsNone(row["data_type"])

    def test_unit_prefers_the_symbol_over_the_iri(self) -> None:
        content = {"sections": [section(rows=1, activities=0)]}
        content["sections"][0]["qualities"][0]["uomSymbol"] = "bar"
        self.assertEqual(stored_view(content)["classes"][0]["qualities"][0]["unit"], "bar")

    def test_recovery_round_trip_is_equal_and_ordered(self) -> None:
        view = stored_view({"sections": [section()]})
        result = compare_views(view, recovered_view(rebuild(view)))
        self.assertTrue(result["equal"])
        self.assertTrue(result["order_preserved"])
        self.assertTrue(all(agree == total for agree, total in result["field_agreement"].values()))

    def test_reordered_rows_are_equal_but_not_order_preserved(self) -> None:
        view = stored_view({"sections": [section(rows=3)]})
        canonical = rebuild(view)
        canonical["Ontologydata"][0]["Mapped_Data"]["Quality"].reverse()
        result = compare_views(view, recovered_view(canonical))
        self.assertTrue(result["equal"])
        self.assertFalse(result["order_preserved"])

    def test_a_dropped_field_is_a_recovery_failure_and_is_named(self) -> None:
        view = stored_view({"sections": [section()]})
        canonical = rebuild(view)
        canonical["Ontologydata"][0]["Mapped_Data"]["Quality"][0]["company_mapping_quality"] = []
        result = compare_views(view, recovered_view(canonical))
        self.assertFalse(result["equal"])
        agree, total = result["field_agreement"]["quality.internal_name"]
        self.assertLess(agree, total)


class ModelAndGenerationTests(unittest.TestCase):
    def test_model_chain_and_audit_expectations(self) -> None:
        model = ModelState()
        model.create_document("d1", "Doc")
        model.commit("d1", "pass", "pass", {"sections": [section()]}, "h2")
        model.reject("d1")
        model.fail("d1")
        model.archive("d1")
        record = model.expected_record("d1")
        self.assertEqual([v["number"] for v in record["versions"]], [1, 2])
        self.assertEqual(record["versions"][0]["status"], "not_validated")
        self.assertEqual(record["audit"][AUDIT_SUCCESS], 1)
        self.assertEqual(record["audit"][AUDIT_REJECTED], 1)
        self.assertEqual(record["audit"][AUDIT_ERROR], 1)
        self.assertEqual(record["audit"][AUDIT_DELETE], 1)
        self.assertEqual(record["audit"][AUDIT_CREATE], 1)
        self.assertFalse(record["active"])
        self.assertEqual(model.active_ids(), [])

    def test_preconditions(self) -> None:
        flags = {"multi_worker": False, "graphdb_control": False}
        self.assertTrue(operation_available("create_document", 0, flags, 3))
        self.assertFalse(operation_available("create_document", 3, flags, 3))
        self.assertFalse(operation_available("save_pass", 0, flags, 3))
        self.assertFalse(operation_available("concurrent_pair", 1, flags, 3))
        self.assertTrue(operation_available("concurrent_pair", 1, {**flags, "multi_worker": True}, 3))
        self.assertFalse(operation_available("attempt_unavailable", 1, flags, 3))
        self.assertTrue(operation_available("relogin", 0, flags, 3))

    def test_generation_is_deterministic_valid_and_covers_every_available_operation(self) -> None:
        weights = generator_weights(CONFIG["operations"])
        flags = {"multi_worker": True, "graphdb_control": True}

        def run(seed):
            rng, active, ops = random.Random(seed), 0, []
            for _ in range(4000):
                op = generate_operation(rng, active, weights, flags, 3)
                ops.append(op)
                active += 1 if op.name == "create_document" else -1 if op.name == "archive" else 0
            return ops

        first, second = run(7), run(7)
        self.assertEqual(first, second)
        self.assertTrue(sequence_is_valid(first, flags, 3))
        self.assertEqual({op.name for op in first}, set(weights))

    def test_registered_weights_and_floors_are_consistent(self) -> None:
        total = sum(item["weight"] for item in CONFIG["operations"])
        steps = CONFIG["sequence"]["steps_per_seed"]
        for item in CONFIG["operations"]:
            if "multi_worker" in item["requires"] or "graphdb_control" in item["requires"]:
                continue
            self.assertLessEqual(item["floor"], steps * item["weight"] / total, item["name"])

    def test_every_registered_seed_meets_every_operation_floor_at_the_registered_length(self) -> None:
        """A sequence depends only on its seed and the model's open-document count, so this is exact."""
        weights = generator_weights(CONFIG["operations"])
        steps = CONFIG["sequence"]["steps_per_seed"]
        for multi_worker in (False, True):
            flags = {"multi_worker": multi_worker, "graphdb_control": True}
            for seed in ro4.registered_seeds():
                rng = random.Random(seed)
                active, counts = 0, Counter()
                for _ in range(steps):
                    op = generate_operation(rng, active, weights, flags, CONFIG["sequence"]["documents_in_flight"])
                    counts[op.name] += 1
                    active += 1 if op.name == "create_document" else -1 if op.name == "archive" else 0
                for item in CONFIG["operations"]:
                    if "multi_worker" in item["requires"] and not multi_worker:
                        continue
                    self.assertGreaterEqual(counts[item["name"]], item["floor"], (seed, multi_worker, item["name"]))

    def test_sequence_validity_rejects_a_save_before_a_create(self) -> None:
        flags = {}
        self.assertFalse(sequence_is_valid([Operation("save_pass")], flags, 3))
        self.assertTrue(sequence_is_valid([Operation("create_document"), Operation("save_pass")], flags, 3))
        self.assertFalse(sequence_is_valid(
            [Operation("create_document"), Operation("archive"), Operation("save_pass")], flags, 3))

    def test_shrinking_keeps_only_the_steps_the_failure_needs(self) -> None:
        ops = [Operation("create_document")] + [Operation("retrieve_version", i) for i in range(40)]
        ops.insert(20, Operation("save_pass", 1))
        ops.insert(30, Operation("attempt_error", 2))

        def fails(candidate):
            names = [op.name for op in candidate]
            return "save_pass" in names and "attempt_error" in names

        reduced, stats = shrink_sequence(
            ops, fails, lambda seq: sequence_is_valid(seq, {}, 3), budget=500
        )
        self.assertEqual([op.name for op in reduced], ["create_document", "save_pass", "attempt_error"])
        self.assertTrue(stats["fixpoint"])

    def test_shrinking_never_returns_an_invalid_sequence_and_respects_the_budget(self) -> None:
        ops = [Operation("create_document"), Operation("save_pass"), Operation("save_pass")]
        reduced, stats = shrink_sequence(
            ops, lambda c: True, lambda seq: sequence_is_valid(seq, {}, 3), budget=1
        )
        self.assertTrue(sequence_is_valid(reduced, {}, 3))
        self.assertLessEqual(stats["evaluations"], 1)

    def test_gate_decision_mapping_is_registered(self) -> None:
        self.assertEqual(
            [expected_gate_http(s) for s in ("pass", "warning", "error", "incomplete")], [200, 200, 422, 503]
        )


def history_row(number, previous, identifier, status="pass", rows=1, created=None, company="A"):
    return {
        "id": identifier, "version": f"{number}.0", "previous": previous, "status": status,
        "summary": json.dumps({"overall_status": status}) if number > 1 else None, "company_id": company,
        "created": created or f"2026-01-01T00:00:{number:02d}", "ontology_rows": rows,
        "quality_rows": rows, "potential_rows": rows, "mapping_rows": rows,
    }


def healthy_pair(versions=3):
    model = ModelState()
    model.create_document("d", "Doc")
    history = [history_row(1, None, "h1", "not_validated", 0)]
    audit = {AUDIT_CREATE: 1}
    for n in range(2, versions + 1):
        model.commit("d", "pass", "pass", {"sections": [section()]}, f"h{n}")
        history.append(history_row(n, f"h{n - 1}", f"h{n}"))
        audit[AUDIT_SUCCESS] = audit.get(AUDIT_SUCCESS, 0) + 1
    snapshot = {
        "document": {"status": "active", "version_latest": f"{versions}.0"},
        "owner_company_id": "A", "history": history, "audit": audit,
    }
    return model.expected_record("d"), snapshot


class InvariantTests(unittest.TestCase):
    def violated(self, expected, snapshot, context=None):
        results = evaluate_invariants(expected, snapshot, context)
        return {name for name, item in results.items() if item["violated"]}

    def test_a_faithful_state_violates_nothing(self) -> None:
        expected, snapshot = healthy_pair()
        self.assertEqual(self.violated(expected, snapshot), set())
        results = evaluate_invariants(expected, snapshot, {})
        self.assertEqual(set(results), set(INVARIANT_IDS))
        self.assertTrue(results["I01"]["checked"] and results["I03"]["checked"] and results["I09"]["checked"])

    def test_an_empty_document_is_vacuous_not_a_pass_that_checked_something(self) -> None:
        results = evaluate_invariants(
            {"versions": [], "audit": {}}, {"document": {}, "history": [], "audit": {}}, {}
        )
        self.assertFalse(any(item["violated"] for item in results.values()))
        self.assertFalse(any(item["checked"] for item in results.values()))

    def test_duplicate_or_decreasing_versions_break_i01_and_i03(self) -> None:
        expected, snapshot = healthy_pair()
        snapshot["history"][2]["version"] = "2.0"
        self.assertTrue({"I01", "I03"} <= self.violated(expected, snapshot))

    def test_a_gap_or_a_cycle_breaks_i03(self) -> None:
        expected, snapshot = healthy_pair(4)
        snapshot["history"][2]["version"] = "4.0"
        snapshot["history"][3]["version"] = "5.0"
        self.assertIn("I03", self.violated(expected, snapshot))
        expected, snapshot = healthy_pair(3)
        snapshot["history"][0]["previous"] = "h3"
        self.assertIn("I03", self.violated(expected, snapshot))
        self.assertIn("cycle", check_chain(snapshot["history"]))

    def test_a_missing_success_audit_row_breaks_i04_and_is_counted_by_i12(self) -> None:
        expected, snapshot = healthy_pair()
        snapshot["audit"][AUDIT_SUCCESS] -= 1
        results = evaluate_invariants(expected, snapshot, {})
        self.assertTrue(results["I04"]["violated"])
        self.assertEqual(results["I12"]["count"], 1)
        self.assertFalse(results["I12"]["violated"])

    def test_a_refusal_that_leaves_rows_breaks_i05(self) -> None:
        expected, snapshot = healthy_pair()
        context = {"refusal": True, "before_totals": {"history": 3, "ontology": 2},
                   "after_totals": {"history": 4, "ontology": 2}}
        self.assertIn("I05", self.violated(expected, snapshot, context))
        context["after_totals"] = dict(context["before_totals"])
        self.assertNotIn("I05", self.violated(expected, snapshot, context))

    def test_archive_must_retain_rows_and_flag_the_document(self) -> None:
        expected, snapshot = healthy_pair()
        context = {"archived_now": True, "before_totals": {"history": 3}, "after_totals": {"history": 3}}
        self.assertIn("I06", self.violated(expected, snapshot, context))   # not flagged archived
        snapshot["document"]["status"] = "archived"
        self.assertNotIn("I06", self.violated(expected, snapshot, context))
        context["after_totals"] = {"history": 2}
        self.assertIn("I06", self.violated(expected, snapshot, context))

    def test_a_leaking_probe_or_foreign_row_breaks_i07(self) -> None:
        expected, snapshot = healthy_pair()
        self.assertIn("I07", self.violated(expected, snapshot, {"tenant_probe": [404, 200]}))
        self.assertNotIn("I07", self.violated(expected, snapshot, {"tenant_probe": [404, 403]}))
        snapshot["history"][1]["company_id"] = "B"
        self.assertIn("I07", self.violated(expected, snapshot, {"tenant_probe": [404]}))

    def test_audit_rows_listed_to_the_other_tenant_break_i07(self) -> None:
        expected, snapshot = healthy_pair()
        self.assertIn("I07", self.violated(expected, snapshot, {"audit_probe": {"other_visible": 2}}))
        self.assertNotIn("I07", self.violated(expected, snapshot, {"audit_probe": {"other_visible": 0}}))

    def test_committed_error_or_incomplete_breaks_i08(self) -> None:
        expected, snapshot = healthy_pair()
        snapshot["history"][2]["status"] = "error"
        self.assertTrue({"I08", "I09"} <= self.violated(expected, snapshot))

    def test_a_downgraded_or_unsummarised_version_breaks_i09_and_i11(self) -> None:
        expected, snapshot = healthy_pair()
        snapshot["history"][2]["status"] = "warning"
        self.assertIn("I09", self.violated(expected, snapshot))
        expected, snapshot = healthy_pair()
        snapshot["history"][2]["summary"] = None
        self.assertIn("I11", self.violated(expected, snapshot))
        expected, snapshot = healthy_pair()
        snapshot["history"][2]["status"] = "not_validated"
        self.assertIn("I11", self.violated(expected, snapshot))

    def test_the_latest_column_divergence_is_counted_not_a_violation(self) -> None:
        expected, snapshot = healthy_pair()
        snapshot["document"]["version_latest"] = "2.0"
        results = evaluate_invariants(expected, snapshot, {})
        self.assertEqual(results["I10"]["count"], 1)
        self.assertFalse(results["I10"]["violated"])

    def test_recovery_failure_breaks_i02(self) -> None:
        expected, snapshot = healthy_pair()
        self.assertIn("I02", self.violated(expected, snapshot, {"recovery": {"equal": False, "field_agreement": {}}}))
        self.assertNotIn("I02", self.violated(expected, snapshot, {"recovery": {"equal": True, "field_agreement": {}}}))

    def test_error_audit_must_match_the_model(self) -> None:
        expected, snapshot = healthy_pair()
        snapshot["audit"][AUDIT_ERROR] = 1
        self.assertIn("I13", self.violated(expected, snapshot))
        expected["audit"][AUDIT_ERROR] = 1
        self.assertNotIn("I13", self.violated(expected, snapshot))

    def test_legacy_commits_are_counted_by_i14(self) -> None:
        model = ModelState()
        model.create_document("d", "Doc")
        model.commit("d", "legacy", "pass", ro4_fixture.legacy_shape({"sections": [section()]}), "h2")
        snapshot = {
            "document": {"status": "active", "version_latest": "2.0"}, "owner_company_id": "A",
            "history": [history_row(1, None, "h1", "not_validated", 0), history_row(2, "h1", "h2", rows=0)],
            "audit": {AUDIT_CREATE: 1, AUDIT_SUCCESS: 1},
        }
        results = evaluate_invariants(model.expected_record("d"), snapshot, {})
        self.assertEqual(results["I14"]["count"], 1)
        self.assertFalse(any(item["violated"] for item in results.values()))

    def test_totals(self) -> None:
        _, snapshot = healthy_pair(3)
        self.assertEqual(snapshot_totals(snapshot)["history"], 3)


# --------------------------------------------------------------------------
# A small in-memory application
# --------------------------------------------------------------------------

class EventCounterTests(unittest.TestCase):
    def test_a_state_is_counted_once_when_it_rises_and_not_again_while_it_holds(self) -> None:
        counter = EventCounter()
        observed = [counter.observe("d", "I13", n) for n in (0, 1, 1, 1, 2, 2)]
        self.assertEqual(observed, [0, 1, 0, 0, 1, 0])
        self.assertEqual(sum(observed), 2)       # two forced failures, not 0+1+1+1+2+2

    def test_documents_are_followed_separately_and_a_fall_counts_for_nothing(self) -> None:
        counter = EventCounter()
        self.assertEqual(counter.observe("a", "I14", 3), 3)
        self.assertEqual(counter.observe("b", "I14", 1), 1)
        self.assertEqual(counter.observe("a", "I14", 2), 0)
        self.assertEqual(counter.observe("a", "I14", 3), 1)

    def test_an_invariant_that_counts_violations_is_passed_through(self) -> None:
        counter = EventCounter()
        self.assertEqual([counter.observe("d", "I04", n) for n in (2, 2, 2)], [2, 2, 2])
        self.assertEqual(STATE_COUNTED, {"I10", "I12", "I13", "I14"})


class AuditProbeTests(unittest.TestCase):
    def listing(self, total, status=200):
        return {"status_code": status, "body": {"total": total, "logs": []} if status == 200 else None}

    def test_the_owner_misses_exactly_the_null_user_rows(self) -> None:
        rows = [{"user_id": "u"}, {"user_id": "u"}, {"user_id": None}]
        result = audit_probe_result(rows, self.listing(3), self.listing(2), self.listing(0))
        self.assertEqual(result["null_user_id_rows"], 1)
        self.assertEqual(result["owner_hidden"], 1)
        self.assertEqual(result["owner_hidden_beyond_null_user"], 0)
        self.assertEqual(result["admin_missing"], 0)
        self.assertEqual(result["other_visible"], 0)

    def test_rows_hidden_beyond_the_blind_spot_and_a_leak_are_reported(self) -> None:
        rows = [{"user_id": "u"}] * 4
        result = audit_probe_result(rows, self.listing(3), self.listing(2), self.listing(1))
        self.assertEqual(result["owner_hidden_beyond_null_user"], 2)
        self.assertEqual(result["admin_missing"], 1)
        self.assertEqual(result["other_visible"], 1)

    def test_a_refusal_counts_as_zero_rows_and_an_error_as_unreadable(self) -> None:
        result = audit_probe_result([], self.listing(0), self.listing(0), self.listing(0, status=403))
        self.assertEqual(result["other_visible"], 0)
        self.assertEqual(result["unreadable"], [])
        result = audit_probe_result([], self.listing(0), self.listing(0, status=500), self.listing(0))
        self.assertEqual(result["unreadable"], ["owner"])


class FakeApp:
    """What the deployed application does to its database, reduced to its decisions."""

    def __init__(self, defect=None):
        self.docs, self.defect, self.store_down, self.clock = {}, defect, False, 0

    def stamp(self):
        self.clock += 1
        return f"2026-01-01T00:{self.clock // 3600:02d}:{self.clock % 3600:04d}"

    def create(self, name):
        identifier = f"d{len(self.docs) + 1}"
        self.docs[identifier] = {
            "active": True, "audit": Counter({AUDIT_CREATE: 1}),
            "history": [{**history_row(1, None, f"{identifier}-1", "not_validated", 0), "created": self.stamp(), "_view": {"classes": []}}],
        }
        return {"document_id": identifier, "document_name": name}

    def save(self, identifier, content):
        doc = self.docs.get(identifier)
        if doc is None or not doc["active"]:
            return 404, None
        sections = content.get("sections")
        if isinstance(sections, list) and any(isinstance(item.get("qualities"), str) for item in sections):
            return 400, {"detail": "malformed"}
        marker = content.get("_marker", "pass")
        if self.store_down:
            doc["audit"][AUDIT_REJECTED] += 1
            return 503, {"detail": "incomplete"}
        if marker == "error":
            doc["audit"][AUDIT_REJECTED] += 1
            return 422, {"detail": "error"}
        classes = [item["pcaClass"].get("classUri") for item in sections if item.get("pcaClass", {}).get("classUri")]
        if len(classes) != len(set(classes)):
            doc["audit"][AUDIT_ERROR] += 1
            if self.defect == "orphans_on_failure":
                doc["history"].append({**history_row(len(doc["history"]) + 1, doc["history"][-1]["id"], f"{identifier}-x", "pass"),
                                       "created": self.stamp(), "_view": {"classes": []}})
            return 500, {"detail": "Internal server error"}
        number = len(doc["history"]) + 1
        status = "pass" if self.defect == "downgrade" else marker
        view = stored_view(content)
        rows = len(view["classes"])
        doc["history"].append({
            **history_row(number, doc["history"][-1]["id"], f"{identifier}-{number}", status, rows),
            "created": self.stamp(), "_view": view,
        })
        if self.defect != "no_audit":
            doc["audit"][AUDIT_SUCCESS] += 1
        return 200, {"version": f"{number}.0", "document_history_id": f"{identifier}-{number}", "validation_status": status}

    def version(self, identifier, history_id):
        doc = self.docs.get(identifier)
        if doc is None or not doc["active"]:
            return 404, None
        for row in doc["history"]:
            if row["id"] == history_id:
                view = row["_view"]
                if self.defect == "drops_internal_name":
                    view = json.loads(json.dumps(view))
                    for item in view["classes"]:
                        for quality in item["qualities"]:
                            quality["internal_name"] = None
                return 200, {"content_json": rebuild(view)}
        return 404, None

    def snapshot(self, identifier):
        doc = self.docs[identifier]
        history = [{k: v for k, v in row.items() if k != "_view"} for row in doc["history"]]
        return {
            "document": {"status": "active" if doc["active"] else "archived", "version_latest": f"{len(history)}.0"},
            "owner_company_id": "A", "history": history, "audit": dict(doc["audit"]), "timestamp_ties": 0,
        }

    def totals(self):
        counts = Counter()
        for doc in self.docs.values():
            for row in doc["history"]:
                counts["history"] += 1
                counts["ontology"] += row["ontology_rows"]
        return {"history": counts["history"], "ontology": counts["ontology"], "quality": 0, "potential": 0, "mapping": 0}


class FakeClient:
    def __init__(self, app, tenant="A", leak=False, audit_leak=False):
        self.app, self.tenant, self.leak, self.audit_leak = app, tenant, leak, audit_leak
        self.login_count = 0

    def observe_audit(self, identifier):
        doc = self.app.docs.get(identifier)
        held = sum(doc["audit"].values()) if doc else 0
        if self.tenant != "A" and not self.audit_leak:
            held = 0
        return {"status_code": 200, "body": {"total": held, "logs": []}}

    def login_fixture_user(self):
        self.login_count += 1

    def create_document(self, name):
        return self.app.create(name)

    def _foreign(self):
        return {"status_code": 200 if self.leak else 404, "body": None}

    def observe_save(self, identifier, content, *, extra=None):
        if self.tenant != "A":
            return self._foreign()
        status, body = self.app.save(identifier, content)
        return {"status_code": status, "body": body}

    def observe_version(self, identifier, history_id):
        if self.tenant != "A":
            return self._foreign()
        status, body = self.app.version(identifier, history_id)
        return {"status_code": status, "body": body}

    def observe_versions(self, identifier):
        if self.tenant != "A":
            return self._foreign()
        doc = self.app.docs.get(identifier)
        return {"status_code": 200 if doc and doc["active"] else 404, "body": {"versions": []}}

    def observe_latest(self, identifier):
        return self.observe_versions(identifier) if self.tenant == "A" else self._foreign()

    observe_document = observe_export = observe_latest

    def observe_archive(self, identifier):
        if self.tenant != "A":
            return self._foreign()
        doc = self.app.docs.get(identifier)
        if doc is None or not doc["active"]:
            return {"status_code": 404, "body": None}
        doc["active"] = False
        doc["audit"][AUDIT_DELETE] += 1
        return {"status_code": 200, "body": {"message": "archived"}}

    def validation_status(self, content):
        return "pass"


def fake_pools():
    pools = ro4_fixture.PayloadPools()
    for number in range(6):
        for kind in ("pass", "warning", "error"):
            content = {"sections": [section(f"urn:class:{number}", f"Class {number}")], "_marker": kind}
            pools.items[kind].append({"content": content, "predicted": kind, "case_id": f"c{number}", "operator": "X"})
    return pools


class StateMachineTests(unittest.TestCase):
    def run_sequence(self, defect=None, steps=400, leak=False, audit_leak=False):
        from validation import ro4_state_machine as sm

        app = FakeApp(defect)
        fixture = SimpleNamespace(pools=fake_pools())
        flags = {"multi_worker": False, "graphdb_control": True}
        api, other = FakeClient(app), FakeClient(app, "B", leak, audit_leak)

        @contextlib.contextmanager
        def outage():
            app.store_down = True
            try:
                yield "container"
            finally:
                app.store_down = False

        run = sm.SeedRun(11, steps, CONFIG, fixture, flags, api, other, api, object())
        self.last_model = run.model
        rng, active, ops = random.Random(11), 0, []
        with mock.patch.object(sm, "document_snapshot", lambda conn, identifier: app.snapshot(identifier)), \
                mock.patch.object(sm, "global_row_counts", lambda conn: app.totals()), \
                mock.patch.object(sm, "audit_rows", lambda conn, identifier: [{"user_id": "u"}] * sum(app.docs[identifier]["audit"].values())), \
                mock.patch.object(sm, "graphdb_unavailable", outage), \
                mock.patch.object(sm, "await_store_ready", lambda *args, **kwargs: True), \
                mock.patch.object(sm, "reinstall_template", lambda *args, **kwargs: 1):
            for step in range(steps):
                op = generate_operation(rng, active, run.weights, flags, run.cap)
                active += 1 if op.name == "create_document" else -1 if op.name == "archive" else 0
                ops.append(op)
                run.step(op, step)
        return run

    def test_a_faithful_application_violates_no_invariant(self) -> None:
        run = self.run_sequence()
        self.assertEqual(run.violations, [])
        self.assertEqual(run.unexpected, [])
        self.assertGreater(run.checked["I02"], 20)
        self.assertGreater(run.counts["save_pass"], 20)
        self.assertGreater(run.counts["force_constraint_failure"], 3)
        self.assertGreater(run.counts["archive"], 1)
        self.assertGreater(run.observed_counts["I13"], 0)
        self.assertGreater(run.observed_counts["I14"], 0)

    def test_audit_ordering_counts_are_events_not_states_summed_over_steps(self) -> None:
        run = self.run_sequence()
        documents = self.last_model.documents.values()
        forced_failures = sum(document.audit[AUDIT_ERROR] for document in documents)
        legacy_commits = sum(
            version.kind in {"legacy", "empty"} for document in documents for version in document.versions
        )
        self.assertEqual(run.observed_counts["I13"], forced_failures)
        self.assertEqual(run.observed_counts["I14"], legacy_commits)
        self.assertEqual(run.observed_counts["I12"], 0)

    def test_the_audit_endpoint_is_probed_and_a_faithful_application_shows_the_owner_every_row(self) -> None:
        run = self.run_sequence()
        totals = run.audit_totals
        self.assertGreater(totals["probes"], 10)
        self.assertEqual(totals["other_visible"], 0)
        self.assertEqual(totals["owner_hidden"], 0)
        self.assertEqual(totals["admin_missing"], 0)
        self.assertGreater(totals["database_rows"], totals["probes"])

    def test_audit_rows_listed_to_the_other_tenant_are_caught_as_an_isolation_violation(self) -> None:
        run = self.run_sequence(audit_leak=True)
        self.assertIn("I07", {v["invariant"] for v in run.violations})
        self.assertGreater(run.audit_totals["other_visible"], 0)

    def test_every_registered_operation_has_a_registered_effect(self) -> None:
        from validation import ro4_state_machine as sm

        self.assertEqual({item["name"] for item in CONFIG["operations"]}, set(sm.EXPECTED_EFFECTS))

    def test_a_missing_audit_row_is_caught(self) -> None:
        run = self.run_sequence("no_audit")
        self.assertIn("I04", {v["invariant"] for v in run.violations})
        self.assertGreater(run.observed_counts["I12"], 0)

    def test_a_status_downgrade_is_caught(self) -> None:
        run = self.run_sequence("downgrade")
        self.assertIn("I09", {v["invariant"] for v in run.violations})

    def test_a_dropped_field_is_caught_as_a_recovery_failure(self) -> None:
        run = self.run_sequence("drops_internal_name")
        self.assertIn("I02", {v["invariant"] for v in run.violations})

    def test_rows_left_after_a_failed_save_are_caught(self) -> None:
        run = self.run_sequence("orphans_on_failure")
        self.assertIn("I05", {v["invariant"] for v in run.violations})

    def test_a_tenant_leak_is_caught(self) -> None:
        run = self.run_sequence(leak=True)
        self.assertIn("I07", {v["invariant"] for v in run.violations})

    def test_the_manifest_digest_is_stable_and_depends_on_the_registration(self) -> None:
        from validation import ro4_state_machine as sm

        flags = {"multi_worker": False}
        first = sm.manifest_digest(1, 100, CONFIG, flags)
        self.assertEqual(first, sm.manifest_digest(1, 100, CONFIG, flags))
        self.assertNotEqual(first, sm.manifest_digest(2, 100, CONFIG, flags))
        self.assertNotEqual(first, sm.manifest_digest(1, 100, CONFIG, {"multi_worker": True}))


# --------------------------------------------------------------------------
# Payloads
# --------------------------------------------------------------------------

class PayloadTests(unittest.TestCase):
    def test_persistable_adds_the_keys_persistence_reads(self) -> None:
        document = {"sections": [{"id": "s", "pcaClass": {"pcaUri": "urn:c", "pcaName": "C"}, "qualities": [], "activities": []}]}
        result = ro4_fixture.persistable(document)
        self.assertEqual(result["sections"][0]["pcaClass"]["classUri"], "urn:c")
        self.assertNotIn("classUri", document["sections"][0]["pcaClass"])

    def test_special_payloads(self) -> None:
        item = {"content": {"sections": [section()]}}
        duplicate = ro4_fixture.duplicate_class_payload(item)
        self.assertEqual(len(duplicate["sections"]), 2)
        self.assertEqual(
            duplicate["sections"][0]["pcaClass"]["classUri"], duplicate["sections"][1]["pcaClass"]["classUri"]
        )
        self.assertEqual(len(ro4_fixture.overlong_unit_payload(item, 51)["sections"][0]["qualities"][0]["uomSymbol"]), 51)
        content, extra = ro4_fixture.forged_payload(item)
        self.assertEqual(extra["overall_status"], "pass")
        self.assertTrue(all(row["status"] == "valid" for row in content["sections"][0]["qualities"]))
        self.assertEqual(ro4_fixture.empty_sections_payload(), {"sections": []})
        self.assertIsInstance(ro4_fixture.malformed_payload()["sections"][0]["qualities"], str)

    def test_overlong_unit_needs_a_quality_row(self) -> None:
        with self.assertRaises(RuntimeError):
            ro4_fixture.overlong_unit_payload({"content": {"sections": [section(rows=0)]}})

    def test_self_check_drops_a_payload_the_live_route_disagrees_with(self) -> None:
        pools = ro4_fixture.PayloadPools()
        pools.items["pass"] = [
            {"content": {"n": 1}, "predicted": "pass", "case_id": "a", "operator": "CLEAN"},
            {"content": {"n": 2}, "predicted": "pass", "case_id": "b", "operator": "CLEAN"},
        ]
        faults = ro4_fixture.self_check(pools, lambda content: "pass" if content["n"] == 1 else "warning")
        self.assertEqual(len(pools.items["pass"]), 1)
        self.assertEqual(faults[0]["observed"], "warning")
        self.assertEqual(len(pools.generator_faults), 1)

    def test_an_empty_pool_fails_loudly(self) -> None:
        with self.assertRaises(RuntimeError):
            ro4_fixture.PayloadPools().pick("pass", 0)

    def test_select_cases_is_distinct_and_deterministic(self) -> None:
        cases = list(range(234))
        chosen = ro4_fixture.select_cases(cases, count=12, stride=5)
        self.assertEqual(len(set(chosen)), 12)
        self.assertEqual(chosen, ro4_fixture.select_cases(cases, count=12, stride=5))

    def test_build_pools_keeps_only_what_the_oracle_predicts(self) -> None:
        cases = [SimpleNamespace(case_id=f"case{i}") for i in range(4)]
        document = {"sections": [section()]}
        statuses = iter(["pass", "warning", "error", "pass", "warning", "warning", "pass", "error", "error", "pass", "pass", "error"])
        with mock.patch.object(ro4_fixture, "clean_document", lambda case, oracle, case_index: json.loads(json.dumps(document))), \
                mock.patch.object(ro4_fixture, "operators", lambda catalogue: [
                    SimpleNamespace(id=name) for name in (
                        "CMP-UNIT", "CMP-DTYPE", "CMP-NAME", "CMP-RTYPE", "IRI-CHAR", "IRI-PCT",
                        "IRI-NOSCHEME", "IRI-SCHEME", "IRI-PORT", "IRI-IPV6")]), \
                mock.patch.object(ro4_fixture, "apply_operator", lambda doc, op, row, **kw: (json.loads(json.dumps(doc)), {})), \
                mock.patch.object(ro4_fixture, "evaluate_document", lambda doc, context: {"overall_status": next(statuses)}):
            pools = ro4_fixture.build_pools(cases, None, None, SimpleNamespace(mentioned=None, applicable=None), {}, pool_size=4)
        self.assertEqual(pools.sizes()["pass"] + len(pools.generator_faults) >= 4, True)
        for kind, items in pools.items.items():
            self.assertTrue(all(item["predicted"] == kind for item in items))


# --------------------------------------------------------------------------
# Database reader
# --------------------------------------------------------------------------

class FakeCursor:
    def __init__(self, tables):
        self.tables, self.description, self._rows = tables, [], []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=()):
        text = " ".join(sql.split())
        for needle, (names, rows) in self.tables.items():
            if needle in text:
                self.description = [SimpleNamespace(name=name) for name in names]
                self._rows = rows
                return
        raise AssertionError(f"unexpected SQL: {text[:80]}")

    def fetchall(self):
        return self._rows

    def fetchone(self):
        return self._rows[0] if self._rows else None


class FakeConnection:
    def __init__(self, tables):
        self.tables = tables

    def cursor(self):
        return FakeCursor(self.tables)


class DatabaseReaderTests(unittest.TestCase):
    def test_snapshot_shapes_rows_and_counts_timestamp_ties(self) -> None:
        import datetime

        moment = datetime.datetime(2026, 1, 1, 0, 0, 1)
        names = ["id", "version", "previous", "status", "summary", "company_id", "created",
                 "ontology_rows", "quality_rows", "potential_rows", "mapping_rows"]
        history = [
            ("h1", "1.0", None, "not_validated", None, "A", moment, 0, 0, 0, 0),
            ("h2", "2.0", "h1", "pass", "{}", "A", moment, 1, 2, 1, 3),
        ]
        conn = FakeConnection({
            "FROM document WHERE": (["status", "version_latest", "company_id"], [("active", "2.0", "A")]),
            "FROM document_history h": (names, history),
            "FROM audit_log": (["action_type", "log_type", "n"], [("DOCUMENT_UPDATE", "success", 1)]),
        })
        snapshot = ro4_db.document_snapshot(conn, "d")
        self.assertEqual(snapshot["audit"], {"DOCUMENT_UPDATE|success": 1})
        self.assertEqual(snapshot["timestamp_ties"], 1)
        self.assertEqual(snapshot["history"][1]["mapping_rows"], 3)
        self.assertEqual(snapshot["owner_company_id"], "A")
        self.assertEqual(ro4_model_totals(snapshot)["quality"], 2)

    def test_the_reader_issues_select_statements_only_and_orders_by_version_on_ties(self) -> None:
        self.assertIn("split_part(h.document_version, '.', 1)::int", ro4_db._HISTORY_SQL)
        self.assertNotIn("INSERT", ro4_db._HISTORY_SQL.upper())

    def test_a_non_empty_database_refuses_the_study(self) -> None:
        conn = FakeConnection({"FROM document": (["n"], [(3,)])})
        with self.assertRaisesRegex(RuntimeError, "empty evaluation database"):
            ro4_db.assert_empty_evaluation_database(conn)
        ro4_db.assert_empty_evaluation_database(FakeConnection({"FROM document": (["n"], [(0,)])}))


def ro4_model_totals(snapshot):
    return snapshot_totals(snapshot)


# --------------------------------------------------------------------------
# Container control and the client
# --------------------------------------------------------------------------

class ContainerTests(unittest.TestCase):
    def test_container_names_follow_the_suffix_and_refuse_anything_else(self) -> None:
        with mock.patch.dict("os.environ", {"ARROWMAPPER_VALIDATION_NAME_SUFFIX": "_ro4"}):
            self.assertEqual(ro4.graphdb_container(), "arrow_mapper_validation_test_graphdb_ro4")
            self.assertEqual(ro4.backend_container(), "arrow_mapper_validation_test_backend_ro4")
        with mock.patch.dict("os.environ", {"ARROWMAPPER_VALIDATION_NAME_SUFFIX": "_prod"}):
            with self.assertRaises(RuntimeError):
                ro4.graphdb_container()

    def test_a_study_running_beside_others_has_a_stack_of_its_own(self) -> None:
        with mock.patch.dict("os.environ", {"ARROWMAPPER_VALIDATION_NAME_SUFFIX": "_ro4_s3"}):
            self.assertEqual(ro4.graphdb_container(), "arrow_mapper_validation_test_graphdb_ro4_s3")
            self.assertEqual(ro4.backend_container(), "arrow_mapper_validation_test_backend_ro4_s3")
        for refused in ("_ro4_s", "_ro4_sx", "_s3", "_ro4_s3_x"):
            with mock.patch.dict("os.environ", {"ARROWMAPPER_VALIDATION_NAME_SUFFIX": refused}):
                with self.assertRaises(RuntimeError):
                    ro4.graphdb_container()

    def test_outage_stops_then_restarts_and_confirms_health(self) -> None:
        calls = []

        def runner(command, timeout=0):
            calls.append(command[1])
            return SimpleNamespace(returncode=0, stdout="healthy\n", stderr="")

        with mock.patch.dict("os.environ", {"ARROWMAPPER_VALIDATION_NAME_SUFFIX": ""}):
            with ro4.graphdb_unavailable(runner=runner):
                self.assertEqual(calls, ["stop"])
        self.assertEqual(calls, ["stop", "start", "inspect"])

    def test_the_container_is_restarted_even_when_the_body_raises(self) -> None:
        calls = []

        def runner(command, timeout=0):
            calls.append(command[1])
            return SimpleNamespace(returncode=0, stdout="healthy", stderr="")

        with mock.patch.dict("os.environ", {"ARROWMAPPER_VALIDATION_NAME_SUFFIX": ""}):
            with self.assertRaises(ValueError):
                with ro4.graphdb_unavailable(runner=runner):
                    raise ValueError("boom")
        self.assertIn("start", calls)

    def test_a_container_that_never_becomes_healthy_is_an_error(self) -> None:
        clock = iter(range(0, 1000, 100))
        runner = lambda command, timeout=0: SimpleNamespace(returncode=0, stdout="starting", stderr="")
        self.assertFalse(ro4.wait_healthy("c", timeout=250, runner=runner, sleep=lambda s: None, clock=lambda: next(clock)))

    def test_store_readiness_waits_for_pass(self) -> None:
        answers = iter(["incomplete", "incomplete", "pass"])
        api = SimpleNamespace(validation_status=lambda content: next(answers))
        self.assertTrue(ro4.await_store_ready(api, {}, sleep=lambda s: None))
        never = SimpleNamespace(validation_status=lambda content: "incomplete")
        ticks = iter(range(0, 10000, 70))
        self.assertFalse(ro4.await_store_ready(never, {}, timeout=100, sleep=lambda s: None, clock=lambda: next(ticks)))

    def test_worker_configuration_records_the_declared_count_and_the_override(self) -> None:
        runner = lambda command, timeout=0: SimpleNamespace(returncode=0, stdout="UID PID\nroot 1\n", stderr="")
        with mock.patch.dict("os.environ", {"ARROWMAPPER_VALIDATION_NAME_SUFFIX": "", "ARROWMAPPER_RO4_BACKEND_WORKERS": "4"}):
            multi = ro4.backend_worker_configuration(runner=runner)
        with mock.patch.dict("os.environ", {"ARROWMAPPER_VALIDATION_NAME_SUFFIX": "", "ARROWMAPPER_RO4_BACKEND_WORKERS": "1"}):
            single = ro4.backend_worker_configuration(runner=runner)
        self.assertEqual(multi["declared_workers"], 4)
        self.assertEqual(multi["compose_override"], "docker-compose.validation.ro4-workers.yml")
        self.assertEqual(len(multi["compose_override_sha256"]), 64)
        self.assertIsNone(single["compose_override"])

    def test_the_override_requests_four_workers(self) -> None:
        text = ro4.COMPOSE_OVERRIDE.read_text(encoding="utf-8")
        self.assertIn('"--workers", "4"', text)
        self.assertEqual(CONFIG["concurrency"]["multi_worker_count"], 4)

    def test_a_second_tenant_session_stays_that_tenant_on_renewal(self) -> None:
        client = ro4.Ro4ApiClient.__new__(ro4.Ro4ApiClient)
        posted = []

        class Session:
            def post(self, url, json=None, timeout=None):
                posted.append(json["email"])
                return SimpleNamespace(
                    status_code=200, raise_for_status=lambda: None,
                    json=lambda: {"access_token": "t", "refresh_token": "r", "expires_in": 3600},
                )

        client.api_url, client.timeout, client.session = "http://localhost:8100", 5.0, Session()
        client.token = client.refresh_token = None
        client._token_expires_at = client._refresh_expires_at = None
        client._fixture_account, client._fixture_role = None, "admin"
        client.login_count = client.token_refresh_count = client.failed_token_refresh_count = client.unexpected_401_count = 0
        client._store_tokens = lambda payload: setattr(client, "token", payload["access_token"])
        client.login_fixture_company("Company B", "user")
        client._login_fixture("user")
        self.assertEqual(posted, ["b@b.com", "b@b.com"])


# --------------------------------------------------------------------------
# Studies
# --------------------------------------------------------------------------

class GateTests(unittest.TestCase):
    def snapshot(self, versions, audit):
        history = [{"status": "pass", "ontology_rows": 1} for _ in range(versions)]
        return {"history": history, "audit": audit, "document": {"version_latest": f"{versions}.0"}}

    def attempt(self, status, before, after, rows_added=0, decision=None, body=None):
        from validation import ro4_validation_gate as gate

        decision = decision or {"class": "error", "http": 422, "persists": False, "validation_status": None,
                                "audit": "DOCUMENT_SAVE_REJECTED|error"}
        snaps = iter([before, after])
        counts = iter([{"history": 1, "ontology": 1}, {"history": 1, "ontology": 1 + rows_added}])
        api = SimpleNamespace(observe_save=lambda *a, **k: {"status_code": status, "body": body or {}})
        with mock.patch.object(gate, "document_snapshot", lambda conn, doc: next(snaps)), \
                mock.patch.object(gate, "global_row_counts", lambda conn: next(counts)):
            return gate.attempt(api, object(), "d", {}, decision)

    def test_a_clean_refusal_matches(self) -> None:
        record = self.attempt(422, self.snapshot(2, {}), self.snapshot(2, {"DOCUMENT_SAVE_REJECTED|error": 1}))
        self.assertTrue(record["matches"])
        self.assertFalse(record["committed_error_or_incomplete"])

    def test_a_refusal_that_wrote_rows_does_not_match(self) -> None:
        record = self.attempt(422, self.snapshot(2, {}), self.snapshot(2, {"DOCUMENT_SAVE_REJECTED|error": 1}), rows_added=1)
        self.assertFalse(record["matches"])

    def test_a_refusal_that_committed_a_version_is_flagged(self) -> None:
        after = self.snapshot(3, {"DOCUMENT_SAVE_REJECTED|error": 1})
        after["history"][-1]["status"] = "error"
        record = self.attempt(422, self.snapshot(2, {}), after)
        self.assertFalse(record["matches"])
        self.assertTrue(record["committed_error_or_incomplete"])

    def test_a_save_must_store_the_decided_status_and_one_audit_row(self) -> None:
        decision = {"class": "pass", "http": 200, "persists": True, "validation_status": "pass", "audit": "DOCUMENT_UPDATE|success"}
        good = self.attempt(200, self.snapshot(2, {}), self.snapshot(3, {"DOCUMENT_UPDATE|success": 1}), decision=decision)
        self.assertTrue(good["matches"])
        no_audit = self.attempt(200, self.snapshot(2, {}), self.snapshot(3, {}), decision=decision)
        self.assertFalse(no_audit["matches"])

    def test_the_malformed_control_requires_no_audit_row_at_all(self) -> None:
        decision = {"class": "malformed_payload_control", "http": 400, "persists": False, "validation_status": None, "audit": None}
        self.assertTrue(self.attempt(400, self.snapshot(2, {}), self.snapshot(2, {}), decision=decision)["matches"])
        self.assertFalse(self.attempt(400, self.snapshot(2, {}), self.snapshot(2, {"DOCUMENT_UPDATE|error": 1}), decision=decision)["matches"])

    def test_a_control_reports_the_ontology_rows_of_the_version_its_own_attempt_committed(self) -> None:
        decision = {"class": "legacy_shape_control", "http": 200, "persists": True, "validation_status": "pass",
                    "audit": "DOCUMENT_UPDATE|success"}
        before = self.snapshot(2, {})
        after = self.snapshot(3, {"DOCUMENT_UPDATE|success": 1})
        after["history"][-1]["ontology_rows"] = 0
        after["history"][0]["ontology_rows"] = 7       # an earlier version with rows must not be mistaken for it
        record = self.attempt(200, before, after, decision=decision)
        self.assertEqual(record["ontology_rows_committed"], 0)
        refused = self.attempt(422, self.snapshot(2, {}), self.snapshot(2, {"DOCUMENT_SAVE_REJECTED|error": 1}))
        self.assertIsNone(refused["ontology_rows_committed"])

    def test_the_post_outage_save_is_a_control_outside_the_confusion_matrix(self) -> None:
        from validation import ro4_validation_gate as gate

        self.assertTrue(gate.RECOVERY_CONTROL.endswith("_control"))

    def test_the_decision_table_is_complete(self) -> None:
        table = ro4.load_json_config("ro4_decision_table.yaml")
        self.assertEqual(
            [item["class"] for item in table["decisions"]],
            ["pass", "warning", "error", "incomplete", "unavailable_mid_sequence"],
        )
        self.assertEqual({item["id"] for item in table["controls"]},
                         {"forged_verdict", "malformed_payload", "empty_sections", "legacy_shape"})
        self.assertGreaterEqual(
            CONFIG["gate"]["attempts_per_class_per_seed"] * 10, CONFIG["gate"]["minimum_attempts_per_class_over_all_seeds"]
        )
        self.assertGreaterEqual(
            CONFIG["gate"]["outage_windows_per_seed"] * CONFIG["gate"]["outage_window_attempts"] * 10,
            CONFIG["gate"]["minimum_attempts_per_class_over_all_seeds"],
        )


class ConcurrencyTests(unittest.TestCase):
    def test_classification(self) -> None:
        from validation import ro4_concurrent_save as cs

        self.assertEqual(cs.classify([200, 500], 1, []), "conflict")
        self.assertEqual(cs.classify([200, 200], 2, []), "serialised")
        self.assertEqual(cs.classify([200, 500], 2, []), "unregistered")      # a version that no 200 explains
        self.assertEqual(cs.classify([500, 500], 0, []), "unregistered")      # nobody won
        self.assertEqual(cs.classify([200, 409], 1, []), "unregistered")
        self.assertEqual(cs.classify([200, 500], 1, ["gap_in_version_numbers"]), "unregistered")
        # More than two saves a batch: a late save can win after the first commit.
        self.assertEqual(cs.classify([200, 500, 500, 500], 1, []), "conflict")
        self.assertEqual(cs.classify([200, 200, 500, 500], 2, []), "contended")
        self.assertEqual(cs.classify([200, 200, 200, 500], 3, []), "contended")
        self.assertEqual(cs.classify([200, 200, 200, 200], 4, []), "serialised")
        self.assertEqual(cs.classify([200, 200, 500, 500], 3, []), "unregistered")    # a version no 200 explains
        self.assertEqual(cs.classify([500, 500, 500, 500], 0, []), "unregistered")

    def test_a_contended_batch_counts_as_a_race_in_the_verdict(self) -> None:
        from validation import ro4_concurrent_save as cs

        _, verdict, _ = cs.merge(
            {"single": self.partial(1, ["serialised"]), "multi": self.partial(4, ["conflict", "contended"])}, CONFIG
        )
        self.assertEqual(verdict, "supported")
        _, verdict, notes = cs.merge(
            {"single": self.partial(1, ["serialised"]), "multi": self.partial(4, ["contended", "serialised"])}, CONFIG
        )
        self.assertEqual(verdict, "partially_supported")
        _, _, notes = cs.merge({"single": self.partial(1, ["contended"]), "multi": self.partial(4, ["conflict"])}, CONFIG)
        self.assertTrue(any("contradicts fact 4" in note for note in notes))

    def pool(self, classes, rows=2):
        sections = lambda name: {"id": f"s-{name}", "pcaClass": {"classUri": f"http://example.test/{name}"},
                                 "qualities": [{"id": f"{name}-q{n}"} for n in range(rows)], "activities": []}
        return SimpleNamespace(items={"pass": [{"content": {"document_id": "d", "sections": [sections(name)]}}
                                                for name in classes]})

    def test_the_race_document_has_one_section_for_each_class_and_validates(self) -> None:
        from validation import ro4_concurrent_save as cs

        content, summary = cs.race_content(self.pool(["A", "B", "C", "A", "B"]), lambda doc: "pass", 12)
        self.assertEqual([s["id"] for s in content["sections"]], ["s-A", "s-B", "s-C"])   # a class only once
        self.assertEqual(summary, {"sections": 3, "rows": 6, "validated_as": "pass", "merged": True})
        capped, summary = cs.race_content(self.pool(["A", "B", "C"]), lambda doc: "pass", 2)
        self.assertEqual(len(capped["sections"]), 2)

    def test_a_merged_document_the_gate_does_not_pass_is_replaced_by_the_largest_single_payload(self) -> None:
        from validation import ro4_concurrent_save as cs

        content, summary = cs.race_content(self.pool(["A", "B", "C"]), lambda doc: "warning", 12)
        self.assertEqual(len(content["sections"]), 1)
        self.assertFalse(summary["merged"])

    def test_the_registered_study_races_four_saves_over_twelve_classes(self) -> None:
        spec = CONFIG["concurrency"]
        self.assertEqual(spec["batch_width"], 4)
        self.assertEqual(spec["race_class_count"], 12)
        self.assertEqual(spec["multi_worker_count"], 4)

    def test_with_a_base_version_exactly_one_save_of_a_batch_may_win(self) -> None:
        from validation import ro4_concurrent_save as cs

        sent = {"base_version_sent": True}
        self.assertEqual(cs.classify([200, 500, 500, 500], 1, [], **sent), "conflict")
        self.assertEqual(cs.classify([200, 200, 500, 500], 2, [], **sent), "unregistered")   # a stale save was accepted
        self.assertEqual(cs.classify([200, 200, 200, 200], 4, [], **sent), "unregistered")
        self.assertEqual(cs.classify([500, 500, 500, 500], 0, [], **sent), "unregistered")
        self.assertEqual(cs.classify([200, 409, 500, 500], 1, [], **sent), "unregistered")
        # Without one, the same codes keep their earlier names.
        self.assertEqual(cs.classify([200, 200, 500, 500], 2, []), "contended")

    def test_the_base_version_sits_beside_the_sections_as_the_editor_sends_it(self) -> None:
        from validation import ro4_concurrent_save as cs

        content = {"sections": [{"id": "s1"}]}
        payload = cs.with_base_version(content, "5.0")
        self.assertEqual(payload, {"sections": [{"id": "s1"}], "Version": "5.0"})
        self.assertNotIn("Version", content)                      # the shared document is not changed
        self.assertEqual(cs.with_base_version(content, None), content)

    def test_a_second_winner_under_a_base_version_fails_the_claim_in_either_configuration(self) -> None:
        from validation import ro4_concurrent_save as cs

        def partial(workers, outcomes):
            return {**self.partial(workers, outcomes), "base_version_sent": True}

        _, verdict, notes = cs.merge({"single": partial(1, ["conflict"]), "multi": partial(4, ["conflict"])}, CONFIG)
        self.assertEqual(verdict, "supported")
        self.assertTrue(any("exactly one save of a batch can win" in note for note in notes))
        self.assertFalse(any("contradicts fact 4" in note for note in notes))
        _, verdict, _ = cs.merge({"single": partial(1, ["conflict"]), "multi": partial(4, ["conflict", "unregistered"])}, CONFIG)
        self.assertEqual(verdict, "not_supported")
        _, verdict, _ = cs.merge({"single": partial(1, ["conflict", "unregistered"]), "multi": partial(4, ["conflict"])}, CONFIG)
        self.assertEqual(verdict, "not_supported")

    def test_the_registered_study_sends_the_base_version(self) -> None:
        self.assertTrue(CONFIG["concurrency"]["send_base_version"])
        text = (Path(__file__).resolve().parents[1] / "ro4_concurrent_save.py").read_text(encoding="utf-8")
        loop = text[text.index("for batch in range(batches):"):text.index("with ThreadPoolExecutor")]
        self.assertIn('before["document"]["version_latest"]', loop)
        self.assertIn("with_base_version(content, base_version)", loop)
        # One version is read for the batch and every save in it sends that same one.
        self.assertEqual(loop.count('["version_latest"]'), 1)
        self.assertLess(loop.index('["version_latest"]'), loop.index("def send(index: int)"))

    def test_every_save_follows_a_warm_up_request_and_the_barrier(self) -> None:
        text = (Path(__file__).resolve().parents[1] / "ro4_concurrent_save.py").read_text(encoding="utf-8")
        send = text[text.index("def send(index: int)"):text.index("with ThreadPoolExecutor")]
        self.assertLess(send.index("observe_versions"), send.index("barrier.wait"))
        self.assertLess(send.index("barrier.wait"), send.index("observe_save"))

    def partial(self, workers, outcomes, batches=1000):
        return {"configuration": {"declared_workers": workers},
                "batches": [{"outcome": outcomes[i % len(outcomes)]} for i in range(batches)]}

    def test_merge_verdicts(self) -> None:
        from validation import ro4_concurrent_save as cs

        _, verdict, notes = cs.merge({"single": self.partial(1, ["serialised"])}, CONFIG)
        self.assertEqual(verdict, "pending")
        self.assertTrue(any("not run" in note for note in notes))
        _, verdict, _ = cs.merge({"single": self.partial(1, ["serialised"]), "multi": self.partial(4, ["conflict"])}, CONFIG)
        self.assertEqual(verdict, "supported")
        _, verdict, notes = cs.merge(
            {"single": self.partial(1, ["serialised"]), "multi": self.partial(4, ["conflict", "serialised"])}, CONFIG
        )
        self.assertEqual(verdict, "partially_supported")
        self.assertTrue(any("did not overlap" in note for note in notes))
        _, verdict, _ = cs.merge(
            {"single": self.partial(1, ["serialised"]), "multi": self.partial(4, ["conflict", "unregistered"])}, CONFIG
        )
        self.assertEqual(verdict, "not_supported")
        _, verdict, _ = cs.merge({"single": self.partial(1, ["serialised"], 10), "multi": self.partial(4, ["conflict"], 10)}, CONFIG)
        self.assertEqual(verdict, "pending")

    def test_a_conflict_under_one_worker_is_reported(self) -> None:
        from validation import ro4_concurrent_save as cs

        _, _, notes = cs.merge({"single": self.partial(1, ["conflict"]), "multi": self.partial(4, ["conflict"])}, CONFIG)
        self.assertTrue(any("contradicts fact 4" in note for note in notes))


class InvariantStudyTests(unittest.TestCase):
    def write_run(self, directory: Path, tamper=False):
        expected, snapshot = healthy_pair(3)
        record = {
            "seed": 1, "step": 0, "operation": {"name": "save_pass"}, "document_id": "d",
            "context": {"op": "save_pass", "recovery": {"equal": True, "order_preserved": True,
                                                         "field_agreement": {"quality.pca_name": [2, 2]}},
                        "tenant_probe": [404]},
            "expected": expected, "snapshot": snapshot,
        }
        record["invariants"] = evaluate_invariants(expected, snapshot, record["context"])
        if tamper:
            record["invariants"]["I01"]["violated"] = True
        path = directory / "artifacts" / "steps" / "1.jsonl.gz"
        path.parent.mkdir(parents=True)
        with gzip.open(path, "wt", encoding="utf-8") as handle:
            handle.write(json.dumps(record) + "\n")
        from validation.common.evidence import sha256_file

        return {"seed": 1, "steps": 1, "step_file": "artifacts/steps/1.jsonl.gz",
                "step_file_sha256": sha256_file(path), "manifest_sha256": "m" * 64}

    def test_offline_replay_recomputes_and_agrees_with_the_live_run(self) -> None:
        from validation import ro4_invariants as inv

        with tempfile.TemporaryDirectory() as raw:
            run = self.write_run(Path(raw))
            summary, extras = inv.summarise_seed(run, Path(raw))
        by_name = {item["name"]: item for item in summary}
        self.assertEqual(extras["disagreements"], 0)
        self.assertEqual(by_name["I02"]["checked"], 1)
        self.assertEqual(sum(item["violated"] for item in summary), 0)
        self.assertEqual(extras["recovery_checked"], 1)
        self.assertEqual(extras["statuses"], {"not_validated": 1, "pass": 2})

    def test_a_live_evaluation_that_disagrees_with_the_recomputation_is_recorded(self) -> None:
        from validation import ro4_invariants as inv

        with tempfile.TemporaryDirectory() as raw:
            run = self.write_run(Path(raw), tamper=True)
            _, extras = inv.summarise_seed(run, Path(raw))
        self.assertEqual(extras["disagreements"], 1)

    def test_a_modified_step_file_is_refused(self) -> None:
        from validation import ro4_invariants as inv

        with tempfile.TemporaryDirectory() as raw:
            run = self.write_run(Path(raw))
            run["step_file_sha256"] = "0" * 64
            with self.assertRaisesRegex(RuntimeError, "no longer matches"):
                inv.summarise_seed(run, Path(raw))

    def test_the_controls_catch_a_wrong_model_and_a_wrong_database(self) -> None:
        from validation import ro4_invariants as inv

        with tempfile.TemporaryDirectory() as raw:
            run = self.write_run(Path(raw))
            _, extras = inv.summarise_seed(run, Path(raw))
        self.assertEqual(extras["control_sampled"], 1)
        self.assertEqual(extras["control_wrong_model_caught"], 1)
        self.assertEqual(extras["control_wrong_snapshot_caught"], 1)
        self.assertEqual(inv.empty_document_control(), {"all_satisfied": True, "all_unchecked": True})

    def test_the_wrong_model_is_seen_by_more_than_one_invariant(self) -> None:
        from validation import ro4_invariants as inv

        with tempfile.TemporaryDirectory() as raw:
            run = self.write_run(Path(raw))
            _, extras = inv.summarise_seed(run, Path(raw))
        self.assertGreaterEqual(len(extras["control_model_fired"]), 2)
        self.assertEqual(extras["control_model_fired"]["I09"], 1)
        self.assertEqual(extras["control_model_fired"]["I13"], 1)

    def test_the_wrong_model_is_caught_on_every_kind_of_step_including_those_with_no_accepted_version(self) -> None:
        from validation import ro4_invariants as inv

        # Every version after the first was refused by the model's own account of it: nothing
        # remains for I09 to examine once the newest is dropped, which is the case that used to slip through.
        expected, snapshot = healthy_pair(3)
        for version in expected["versions"][1:]:
            version["status"] = "error"
        wrong = inv.perturb_model(expected)
        fired = {name for name, item in evaluate_invariants(wrong, snapshot, {}).items() if item["violated"]}
        self.assertTrue({"I09", "I13"} <= fired)
        # The unperturbed model leaves I13 quiet against the same snapshot, so the perturbation is what fired it.
        quiet = {name for name, item in evaluate_invariants(expected, snapshot, {}).items() if item["violated"]}
        self.assertNotIn("I13", quiet)

    def test_the_perturbation_does_not_change_the_original_record(self) -> None:
        from validation import ro4_invariants as inv

        expected, _ = healthy_pair(3)
        before = json.dumps(expected, sort_keys=True)
        inv.perturb_model(expected)
        self.assertEqual(json.dumps(expected, sort_keys=True), before)

    def test_offline_observed_counts_are_events_not_states_summed_over_steps(self) -> None:
        from validation import ro4_invariants as inv
        from validation.common.evidence import sha256_file

        expected, snapshot = healthy_pair(2)
        expected["audit"][AUDIT_ERROR] = 3
        snapshot["audit"][AUDIT_ERROR] = 3
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "artifacts" / "steps" / "1.jsonl.gz"
            path.parent.mkdir(parents=True)
            with gzip.open(path, "wt", encoding="utf-8") as handle:
                for step in range(5):          # the same three failures held for five steps
                    context = {"op": "retrieve_version"}
                    record = {"seed": 1, "step": step, "operation": {"name": "retrieve_version"}, "document_id": "d",
                              "context": context, "expected": expected, "snapshot": snapshot,
                              "invariants": evaluate_invariants(expected, snapshot, context)}
                    handle.write(json.dumps(record) + "\n")
            run = {"seed": 1, "steps": 5, "step_file": "artifacts/steps/1.jsonl.gz",
                   "step_file_sha256": sha256_file(path), "manifest_sha256": "m" * 64}
            summary, _ = inv.summarise_seed(run, Path(raw))
        by_name = {item["name"]: item for item in summary}
        self.assertEqual(by_name["I13"]["observed"], 3)
        self.assertEqual(by_name["I13"]["checked"], 5)


class InvariantChecksTests(unittest.TestCase):
    """What ro4_invariants.py concludes from the invariant table, per claim it speaks for."""

    def rows(self, violations=None, transitions=100_000, controls=0, recovery=(10, 0)):
        violations = violations or {}
        rows = []
        for name in INVARIANT_IDS:
            rows.append({
                "kind": "invariant", "seed": "1", "invariant": name, "name": name, "expected": "x",
                "steps": str(transitions), "checked": str(recovery[0] if name == "I02" else 10),
                "violations": str(recovery[1] if name == "I02" else violations.get(name, 0)),
                "observed": "0", "first_violation_step": "", "per_1000_steps": "",
            })
        rows.append({"kind": "control", "seed": "ALL", "invariant": "CONTROL", "name": "c", "expected": "",
                     "steps": "1", "checked": "1", "violations": str(controls), "observed": "0"})
        return rows

    def derive(self, rows, state_machine=None):
        from validation import ro4_invariants as inv

        return inv.derive_checks(rows, state_machine)

    def test_a_clean_full_run_supports_all_three_claims(self) -> None:
        claims, metrics, _ = self.derive(self.rows())
        self.assertEqual(set(claims.values()), {"supported"})
        self.assertEqual(metrics["semantic_recovery_rate"], 1.0)

    def test_the_file_speaks_for_exactly_the_three_claims(self) -> None:
        claims, _, _ = self.derive(self.rows())
        self.assertEqual(set(claims), {"C-RQ-SAVE-GATE", "C-RQ-VERSION-AUDIT", "C-RO4-RECOVERY"})

    def test_a_committed_error_document_fails_the_gate_and_the_version_claim(self) -> None:
        claims, _, _ = self.derive(self.rows({"I08": 1}))
        self.assertEqual(claims["C-RQ-SAVE-GATE"], "not_supported")
        self.assertEqual(claims["C-RQ-VERSION-AUDIT"], "not_supported")
        self.assertEqual(claims["C-RO4-RECOVERY"], "supported")

    def test_a_recovery_failure_fails_the_version_claim_only(self) -> None:
        claims, _, _ = self.derive(self.rows(recovery=(10, 1)))
        self.assertEqual(claims["C-RQ-VERSION-AUDIT"], "not_supported")
        self.assertEqual(claims["C-RO4-RECOVERY"], "supported")
        self.assertEqual(claims["C-RQ-SAVE-GATE"], "supported")

    def test_orphans_fail_the_recovery_claim(self) -> None:
        claims, _, _ = self.derive(self.rows({"I05": 2}))
        self.assertEqual(claims["C-RO4-RECOVERY"], "not_supported")

    def test_a_short_run_leaves_the_version_claim_pending(self) -> None:
        claims, _, notes = self.derive(self.rows(transitions=500))
        self.assertEqual(claims["C-RQ-VERSION-AUDIT"], "pending")
        self.assertTrue(any("registered 10000" in note for note in notes))

    def test_no_invariant_table_is_pending_everywhere(self) -> None:
        claims, _, _ = self.derive([])
        self.assertEqual(set(claims.values()), {"pending"})

    def test_a_broken_checker_control_leaves_the_version_claim_pending_not_failed(self) -> None:
        claims, metrics, notes = self.derive(self.rows(controls=1))
        self.assertEqual(claims["C-RQ-VERSION-AUDIT"], "pending")
        self.assertEqual(metrics["control_failures"], 1)
        self.assertTrue(any("checker-control" in note for note in notes))

    def test_an_observed_violation_still_outranks_a_broken_control(self) -> None:
        claims, _, _ = self.derive(self.rows({"I09": 1}, controls=1))
        self.assertEqual(claims["C-RQ-VERSION-AUDIT"], "not_supported")

    def test_a_live_evaluation_that_disagrees_with_its_replay_leaves_the_claim_pending(self) -> None:
        rows = self.rows()
        rows[0]["agrees_with_live"] = 0
        claims, metrics, _ = self.derive(rows)
        self.assertEqual(claims["C-RQ-VERSION-AUDIT"], "pending")
        self.assertEqual(metrics["replay_disagreements"], 1)

    def test_sensitivity_rows_report_and_never_count_as_control_misses(self) -> None:
        from validation import ro4_invariants as inv

        rows = self.rows()
        rows.append({"kind": "control_sensitivity", "seed": "ALL", "invariant": "I09", "name": "wrong_model_state",
                     "expected": "", "steps": "10", "checked": "10", "violations": "7", "observed": "3"})
        self.assertEqual(inv.control_failures(rows), 0)

    def test_the_audit_ordering_counts_name_the_measure_and_the_event_counts(self) -> None:
        rows = self.rows()
        for row in rows:
            if row.get("invariant") == "I13":
                row["observed"] = "465"
        _, metrics, _ = self.derive(rows)
        counts = metrics["audit_ordering_counts"]
        self.assertEqual(counts["invariant_13_forced_failure_events"], 465)
        self.assertIn("events", counts["measure"])

    def test_a_descriptive_wilson_interval_sits_beside_the_recovery_and_audit_rates(self) -> None:
        from validation import ro4_invariants as inv

        _, metrics, _ = self.derive(self.rows())
        low, high = metrics["semantic_recovery_wilson_95"]
        self.assertLess(low, 1.0)
        self.assertAlmostEqual(high, 1.0, places=6)
        self.assertIsNone(inv.descriptive_interval(0, 0))

    def test_the_audit_blind_spot_comes_from_the_state_machine_evidence(self) -> None:
        audit = {"probes": 100, "database_rows": 300, "null_user_id_rows": 0, "owner_hidden": 0, "other_visible": 0}
        _, metrics, notes = self.derive(self.rows(), {"metrics": {"audit_api": audit}})
        self.assertEqual(metrics["audit_api"], audit)
        self.assertTrue(any("probed 100 times" in note for note in notes))
        _, _, notes = self.derive(self.rows())
        self.assertTrue(any("not probed" in note for note in notes))


class ClaimTraceabilityTests(unittest.TestCase):
    """The claims are updated from the study evidence itself; RO4 has no verdict step of its own."""

    def verdicts(self, files):
        from validation.claim_traceability import compute_verdicts

        claims = json.loads((ro4.CONFIG_ROOT / "claims.yaml").read_text(encoding="utf-8"))
        claims["claims"] = [item for item in claims["claims"] if item["id"].startswith(("C-RQ-SAVE", "C-RQ-VERSION", "C-RO4"))]
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            for name, payload in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(payload) if isinstance(payload, dict) else payload, encoding="utf-8")
            compute_verdicts(claims, root)
        return {item["id"]: item["verdict"] for item in claims["claims"]}

    def everything(self, **overrides):
        files = {
            "ro3/metrics.json": {"verdict": "not_supported", "metrics": {"claim_verdicts": {"C-RQ-SEVERITY": "not_supported"}}},
            "ro4/state_machine_runs.json": {"verdict": "supported"},
            "ro4/validation_gate.json": {"verdict": "supported"},
            "ro4/transaction_failures.json": {"verdict": "supported"},
            "ro4/concurrent_saves.json": {"verdict": "supported"},
            "ro4/invariants.csv": "kind\n",
            "ro4/invariant_checks.json": {"verdict": "supported", "metrics": {"claim_verdicts": {
                "C-RQ-SAVE-GATE": "supported", "C-RQ-VERSION-AUDIT": "supported", "C-RO4-RECOVERY": "supported"}}},
        }
        files.update(overrides)
        return files

    def test_no_claim_names_a_separate_verdict_file(self) -> None:
        claims = json.loads((ro4.CONFIG_ROOT / "claims.yaml").read_text(encoding="utf-8"))
        for item in claims["claims"]:
            self.assertNotIn("ro4/verdict.json", item["evidence_files"], item["id"])
        prereg = json.loads((ro4.CONFIG_ROOT / "preregistration.yaml").read_text(encoding="utf-8"))
        study = next(item for item in prereg["studies"] if item["id"] == "E-RO4")
        self.assertNotIn("ro4/verdict.json", study["planned_outputs"])
        self.assertIn("ro4/invariant_checks.json", study["planned_outputs"])
        self.assertFalse((Path(ro4.__file__).parents[1] / "ro4_verdict.py").exists())

    def test_each_claim_follows_the_weakest_of_its_own_evidence(self) -> None:
        result = self.verdicts(self.everything())
        self.assertEqual(set(result.values()), {"supported"})

    def test_another_objectives_failure_does_not_fail_the_save_gate(self) -> None:
        # ro3/metrics.json is not_supported for its own claims; it names no verdict for the gate.
        self.assertEqual(self.verdicts(self.everything())["C-RQ-SAVE-GATE"], "supported")

    def test_a_study_that_fails_moves_only_its_claim_and_at_once(self) -> None:
        result = self.verdicts(self.everything(**{"ro4/validation_gate.json": {"verdict": "not_supported"}}))
        self.assertEqual(result["C-RQ-SAVE-GATE"], "not_supported")
        self.assertEqual(result["C-RQ-VERSION-AUDIT"], "supported")
        result = self.verdicts(self.everything(**{"ro4/concurrent_saves.json": {"verdict": "partially_supported"}}))
        self.assertEqual(result["C-RO4-RECOVERY"], "partially_supported")
        result = self.verdicts(self.everything(**{"ro4/state_machine_runs.json": {"verdict": "not_supported"}}))
        self.assertEqual(result["C-RQ-VERSION-AUDIT"], "not_supported")

    def test_the_invariant_checks_speak_per_claim(self) -> None:
        checks = {"verdict": "not_supported", "metrics": {"claim_verdicts": {
            "C-RQ-SAVE-GATE": "supported", "C-RQ-VERSION-AUDIT": "not_supported", "C-RO4-RECOVERY": "supported"}}}
        result = self.verdicts(self.everything(**{"ro4/invariant_checks.json": checks}))
        self.assertEqual(result["C-RQ-VERSION-AUDIT"], "not_supported")
        self.assertEqual(result["C-RQ-SAVE-GATE"], "supported")
        self.assertEqual(result["C-RO4-RECOVERY"], "supported")

    def test_a_study_that_has_not_run_leaves_its_claims_pending(self) -> None:
        files = self.everything()
        del files["ro4/transaction_failures.json"]
        result = self.verdicts(files)
        self.assertEqual(result["C-RO4-RECOVERY"], "pending")
        self.assertEqual(result["C-RQ-VERSION-AUDIT"], "supported")


class RegistrationTests(unittest.TestCase):
    def test_registered_inputs_match_their_hashes(self) -> None:
        ro4.verify_ro4_config_hashes()

    def test_the_fourteen_invariants_are_registered_in_order(self) -> None:
        config = ro4.load_json_config("ro4_invariants.yaml")
        self.assertEqual([item["id"] for item in config["invariants"]], list(INVARIANT_IDS))

    def test_the_sequence_registers_its_audit_probe_class_coverage_and_floor_rule(self) -> None:
        sequence = CONFIG["sequence"]
        self.assertGreater(sequence["audit_probe_every"], 0)
        self.assertIn("multi_worker", sequence["floor_applicability_rule"])
        self.assertIn("graphdb_control", sequence["floor_applicability_rule"])
        self.assertEqual((sequence["class_count"], CONFIG["class_selection"]["stride"]), (12, 5))

    def test_what_gates_a_verdict_is_registered_in_the_preregistration(self) -> None:
        prereg = json.loads((ro4.CONFIG_ROOT / "preregistration.yaml").read_text(encoding="utf-8"))
        study = next(item for item in prereg["studies"] if item["id"] == "E-RO4")
        metrics = " ".join(study["metrics"])
        criteria = " ".join(study["acceptance_criteria"])
        for needle in ("checker controls", "step-file hash", "audit list endpoint", "class coverage", "Wilson"):
            self.assertIn(needle, metrics)
        for needle in ("every checker control behaves", "waived", "audit list endpoint"):
            self.assertIn(needle, criteria)

    def test_ten_registered_seeds(self) -> None:
        self.assertEqual(len(ro4.registered_seeds()), 10)

    def test_invariants_one_to_eleven_are_the_ones_that_decide_a_claim(self) -> None:
        config = ro4.load_json_config("ro4_invariants.yaml")
        weighted = {item["id"] for item in config["invariants"] if item["verdict_weight"] == "claim"}
        self.assertEqual(weighted, {f"I{n:02d}" for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 11)})


def read_status(path):
    """Read a status file, retrying while the heartbeat thread is replacing it (Windows refuses the read)."""
    import time

    for attempt in range(40):
        try:
            return json.loads(Path(path).read_text(encoding="utf-8"))
        except (PermissionError, FileNotFoundError, ValueError):
            if attempt == 39:
                raise
            time.sleep(0.02)


class LoggingTests(unittest.TestCase):
    def moment(self, text):
        return ro4_log._parse_stamp(text)

    def test_a_study_log_writes_a_running_status_and_then_a_finished_one(self) -> None:
        import io

        with tempfile.TemporaryDirectory() as raw:
            stream = io.StringIO()
            with ro4_log.StudyLog("ro4_demo", root=Path(raw), stream=stream) as log:
                log.stage("sequence", seed=7, step="10/100")
                status = read_status(Path(raw) / "ro4_demo.status.json")
                self.assertEqual((status["state"], status["stage"], status["pid"]), ("running", "sequence", os.getpid()))
                self.assertEqual(status["progress"]["seed"], 7)
                log.finish(0, "supported")
            final = read_status(Path(raw) / "ro4_demo.status.json")
            self.assertEqual(final["state"], "finished")
            self.assertEqual(final["outcome"]["verdict"], "supported")
            self.assertIn("ro4_demo | stage sequence", stream.getvalue())
            self.assertIn("seed=7", (Path(raw) / "ro4_demo.log").read_text(encoding="utf-8"))

    def test_an_exception_leaves_a_failed_status_and_propagates(self) -> None:
        import io

        with tempfile.TemporaryDirectory() as raw:
            with self.assertRaises(RuntimeError):
                with ro4_log.StudyLog("ro4_demo", root=Path(raw), stream=io.StringIO()):
                    raise RuntimeError("the store never came back")
            final = read_status(Path(raw) / "ro4_demo.status.json")
        self.assertEqual(final["state"], "failed")
        self.assertIn("the store never came back", final["outcome"]["error"])

    def test_a_non_zero_exit_code_is_a_failed_state(self) -> None:
        import io

        with tempfile.TemporaryDirectory() as raw:
            code = ro4_log.run_logged("ro4_demo", lambda: 1, root=Path(raw), stream=io.StringIO())
            final = read_status(Path(raw) / "ro4_demo.status.json")
        self.assertEqual((code, final["state"]), (1, "failed"))

    def test_the_heartbeat_refreshes_while_the_study_is_busy(self) -> None:
        import io
        import time

        with tempfile.TemporaryDirectory() as raw:
            with ro4_log.StudyLog("ro4_demo", root=Path(raw), heartbeat_seconds=0.05, stream=io.StringIO()) as log:
                first = read_status(Path(raw) / "ro4_demo.status.json")["elapsed_seconds"]
                time.sleep(0.4)
                later = read_status(Path(raw) / "ro4_demo.status.json")["elapsed_seconds"]
                log.finish(0)
        self.assertGreater(later, first)

    def test_event_reaches_the_open_study_and_falls_back_to_the_console(self) -> None:
        import io

        with tempfile.TemporaryDirectory() as raw:
            stream = io.StringIO()
            with ro4_log.StudyLog("ro4_demo", root=Path(raw), stream=stream) as log:
                ro4_log.event("store ready", after_s=4)
                log.finish(0)
            self.assertIn("store ready | after_s=4", stream.getvalue())
        self.assertIsInstance(ro4_log.current(), ro4_log._ConsoleLog)

    def test_status_classification(self) -> None:
        status = {"study": "s", "state": "running", "pid": 1, "host": "elsewhere", "heartbeat_seconds": 10,
                  "updated_at": "2026-10-06T15:00:00+03:00"}
        near, far = self.moment("2026-10-06T15:00:20+03:00"), self.moment("2026-10-06T15:10:00+03:00")
        self.assertEqual(ro4_log.classify_status(status, now=near)[0], "running")
        self.assertEqual(ro4_log.classify_status(status, now=far)[0], "stalled")
        same_host = {**status, "host": ro4_log.socket.gethostname()}
        self.assertEqual(ro4_log.classify_status(same_host, now=near, exists=lambda pid: False)[0], "dead")
        self.assertEqual(ro4_log.classify_status(same_host, now=near, exists=lambda pid: True)[0], "running")
        self.assertEqual(ro4_log.classify_status({**status, "state": "finished"}, now=far)[0], "finished")
        self.assertEqual(ro4_log.classify_status({**status, "state": "failed", "outcome": {}}, now=far)[0], "failed")
        self.assertEqual(ro4_log.classify_status({"state": "running"}, now=near)[0], "unknown")

    def test_stamps_are_helsinki_time_and_older_utc_stamps_still_read(self) -> None:
        from datetime import datetime, timezone

        summer = datetime(2026, 7, 1, 9, 0, 0, tzinfo=timezone.utc)
        winter = datetime(2026, 12, 1, 9, 0, 0, tzinfo=timezone.utc)
        self.assertEqual(ro4_log._stamp(summer), "2026-07-01T12:00:00+03:00")
        self.assertEqual(ro4_log._stamp(winter), "2026-12-01T11:00:00+02:00")
        self.assertEqual(ro4_log._parse_stamp("2026-10-06T12:00:00Z"), self.moment("2026-10-06T15:00:00+03:00"))
        status = {"state": "running", "pid": 1, "host": "elsewhere", "heartbeat_seconds": 10, "updated_at": "2026-10-06T12:00:00Z"}
        self.assertEqual(ro4_log.classify_status(status, now=self.moment("2026-10-06T15:00:20+03:00"))[0], "running")

    def test_this_process_exists_and_an_impossible_one_does_not(self) -> None:
        self.assertTrue(ro4_log.process_exists(os.getpid()))
        self.assertFalse(ro4_log.process_exists(0))

    def test_the_status_listing_names_every_study(self) -> None:
        import io

        with tempfile.TemporaryDirectory() as raw:
            for name in ("ro4_a", "ro4_b"):
                with ro4_log.StudyLog(name, root=Path(raw), stream=io.StringIO()) as log:
                    log.finish(0)
            lines = list(ro4_log.render_statuses(ro4_log.read_statuses(Path(raw))))
        self.assertEqual(sum("FINISHED" in line for line in lines), 2)

    def test_the_rate_limiter_and_the_eta(self) -> None:
        ticks = iter([0.0, 5.0, 11.0, 12.0, 25.0])
        every = ro4_log.Every(10.0, clock=lambda: next(ticks))
        self.assertEqual([every.due(), every.due(), every.due(), every.due()], [False, True, False, True])
        self.assertEqual(ro4_log.eta_text(50, 100, 0.0, clock=lambda: 100.0), "eta 1m40s")
        self.assertEqual(ro4_log.eta_text(0, 100, 0.0, clock=lambda: 1.0), "eta unknown")

    def test_container_control_logs_what_it_does(self) -> None:
        import io

        calls = []

        def runner(command, **kwargs):
            calls.append(command)
            return SimpleNamespace(returncode=0, stdout="healthy", stderr="")

        with mock.patch.dict(os.environ, {"ARROWMAPPER_VALIDATION_NAME_SUFFIX": ""}), \
                tempfile.TemporaryDirectory() as raw:
            stream = io.StringIO()
            with ro4_log.StudyLog("ro4_demo", root=Path(raw), stream=stream) as log:
                with ro4.graphdb_unavailable(runner=runner):
                    pass
                log.finish(0)
        text = stream.getvalue()
        self.assertIn("stopping the store", text)
        self.assertIn("starting the store again", text)
        self.assertIn("container healthy", text)


class StableBlankNodeTests(unittest.TestCase):
    """Installing the seed's template again must leave the store as it was."""

    @staticmethod
    def graph():
        from rdflib import BNode, Graph, URIRef
        from rdflib.namespace import OWL, RDF, RDFS

        graph = Graph()
        for owner, filler in (("A", "Q1"), ("A", "Q2"), ("B", "Q1")):
            node = BNode()
            graph.add((URIRef(f"http://example.test/{owner}"), RDFS.subClassOf, node))
            graph.add((node, RDF.type, OWL.Restriction))
            graph.add((node, OWL.onProperty, URIRef("http://example.test/hasQuality")))
            graph.add((node, OWL.someValuesFrom, URIRef(f"http://example.test/{filler}")))
        return graph

    def test_the_same_graph_always_gives_the_same_triples_and_no_blank_nodes(self) -> None:
        from rdflib import BNode

        from validation.common.graph_load import stable_blank_nodes

        first, second = stable_blank_nodes(self.graph()), stable_blank_nodes(self.graph())
        self.assertEqual(len(first), len(self.graph()))
        self.assertEqual(set(first), set(second))
        self.assertFalse(any(isinstance(term, BNode) for triple in first for term in triple))

    def test_restrictions_with_the_same_content_on_different_classes_stay_separate(self) -> None:
        from rdflib.namespace import OWL, RDF

        from validation.common.graph_load import stable_blank_nodes

        graph = stable_blank_nodes(self.graph())
        self.assertEqual(len(set(graph.subjects(RDF.type, OWL.Restriction))), 3)

    def test_sending_the_graph_twice_leaves_one_copy_in_a_store(self) -> None:
        from rdflib import Graph

        from validation.common.graph_load import condition_graph_batches, stable_blank_nodes

        store = Graph()
        for _ in range(3):
            for batch in condition_graph_batches(stable_blank_nodes(self.graph()), 500):
                for triple in batch:
                    store.add(triple)
        self.assertEqual(len(store), len(self.graph()))

    def test_blank_restrictions_double_in_a_store_each_time_they_are_sent(self) -> None:
        """The behaviour the stable names remove: every send of the same Turtle is a new set of nodes."""
        from rdflib import Graph

        from validation.common.graph_load import condition_graph_batches

        store = Graph()
        for _ in range(3):
            for batch in condition_graph_batches(self.graph(), 500):
                reparsed = Graph().parse(data=batch.serialize(format="turtle"), format="turtle")
                for triple in reparsed:
                    store.add(triple)
        self.assertEqual(len(store), 3 * len(self.graph()))

    def test_the_fixture_uses_them_only_when_the_runner_asks(self) -> None:
        with mock.patch.dict("os.environ", {}, clear=False):
            os.environ.pop("ARROWMAPPER_RO4_STABLE_BLANK_NODES", None)
            self.assertFalse(ro4_fixture.stable_blank_nodes_enabled())
        with mock.patch.dict("os.environ", {"ARROWMAPPER_RO4_STABLE_BLANK_NODES": "1"}):
            self.assertTrue(ro4_fixture.stable_blank_nodes_enabled())

    def test_the_reinstall_and_the_first_install_ask_for_the_same_nodes(self) -> None:
        seen = []

        def record(client, graph, name, **kwargs):
            seen.append(kwargs.get("stable_blank_nodes_in_graph"))
            return 0

        fixture = SimpleNamespace(condition_graph=self.graph(), graph_name="urn:g", batch_size=500)
        with mock.patch.dict("os.environ", {"ARROWMAPPER_RO4_STABLE_BLANK_NODES": "1"}),                 mock.patch("validation.common.graph_load.load_condition_graph", record):
            ro4_fixture.reinstall_template(object(), fixture)
        self.assertEqual(seen, [True])


if __name__ == "__main__":
    unittest.main()
