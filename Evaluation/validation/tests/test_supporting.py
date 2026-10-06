"""Tests for the supporting studies, the finaliser, the runner wiring and the registry."""

from __future__ import annotations

import csv
import hashlib
import json
import random
import os
import re
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from validation import claim_traceability as trace
from validation import finalize_outputs as fin
from validation import supporting_single_command_deployment as dep
from validation import supporting_tenant_isolation as iso
from validation.clear_ro_outputs import SCRIPT_OUTPUTS, SCRIPT_REQUIRES, clear_ro_output
from validation.common import supporting as sup
from validation.common import supporting_cases as cases
from validation.common.evidence import write_evidence

PACKAGE = Path(__file__).resolve().parents[1]
RUNNER = PACKAGE.parent / "run_validations.sh"
SCHEMA = json.loads((PACKAGE / "config" / "evidence_schema.json").read_text(encoding="utf-8"))


def evidence_file(directory: Path, name: str, **overrides) -> Path:
    path = directory / name
    write_evidence(
        path, study_id=overrides.pop("study_id", "E-RO9"), observations={}, metrics={"n": 1},
        verdict_value=overrides.pop("verdict", "supported"), seeds=[1, 2], limitations=["a limit"],
    )
    return path


class SchemaTests(unittest.TestCase):
    def test_a_genuine_evidence_file_is_valid(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            path = evidence_file(Path(raw), "x.json")
            self.assertEqual(fin.validate(json.loads(path.read_text(encoding="utf-8")), SCHEMA), [])

    def test_missing_wrong_and_unknown_values_are_reported(self) -> None:
        errors = fin.validate({"schema_version": 2, "study_id": "x", "verdict": "great"}, SCHEMA)
        text = " ".join(errors)
        self.assertIn("missing required 'observations'", text)
        self.assertIn("missing required 'provenance'", text)
        self.assertIn("is not one of", text)
        self.assertIn("does not match", text)

    def test_booleans_are_not_integers_and_nested_types_are_checked(self) -> None:
        payload = {
            "schema_version": 1, "study_id": "E-X", "observations": {}, "metrics": {}, "verdict": "pending",
            "limitations": [1], "provenance": {"created_at_utc": "2026-01-01T00:00:00", "runtime": {"python": "3", "platform": "p"}, "seeds": [True]},
        }
        errors = fin.validate(payload, SCHEMA)
        self.assertTrue(any("limitations[0]" in error for error in errors))
        self.assertTrue(any("seeds[0]" in error for error in errors))


class SidecarTests(unittest.TestCase):
    def test_sidecar_states(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            directory = Path(raw)
            path = evidence_file(directory, "x.json")
            self.assertEqual(fin.sidecar_state(path), "ok")
            crlf = directory / "y.json"
            crlf.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
            (directory / "y.json.sha256").write_text((directory / "x.json.sha256").read_text(encoding="utf-8"), encoding="utf-8")
            self.assertEqual(fin.sidecar_state(crlf), "ok_after_line_ending_normalisation")
            path.write_text(path.read_text(encoding="utf-8") + " ", encoding="utf-8")
            self.assertEqual(fin.sidecar_state(path), "mismatch")
            self.assertEqual(fin.sidecar_state(directory / "none.json"), "missing")

    def test_discovery_and_checks(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / "ro1").mkdir()
            (root / "supporting").mkdir()
            good = evidence_file(root / "ro1", "good.json")
            evidence_file(root / "ro1", "case_manifest.json")
            (root / "ro1" / "other.json").write_text(json.dumps({"hello": 1}), encoding="utf-8")
            broken = root / "ro1" / "broken.json"
            broken.write_text(json.dumps({"study_id": "E-RO9", "verdict": "pending"}), encoding="utf-8")
            found = {path.name for path in fin.discover_evidence(root)}
            self.assertEqual(found, {"good.json", "broken.json"})
            rows = {row["file"]: row for row in fin.check_evidence(fin.discover_evidence(root), SCHEMA, root)}
            self.assertTrue(rows["ro1/good.json"]["schema_valid"])
            self.assertFalse(rows["ro1/broken.json"]["schema_valid"])
            self.assertEqual(rows["ro1/broken.json"]["sidecar"], "missing")

    def test_tables_skip_the_traceability_csv_and_flag_a_missing_sidecar(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            (root / "supporting").mkdir()
            (root / "ro1").mkdir()
            (root / "supporting" / "claim_traceability.csv").write_text("a,b\n", encoding="utf-8")
            (root / "ro1" / "table.csv").write_text("a,b\n1,2\n", encoding="utf-8")
            tables = fin.check_tables(root)
            self.assertEqual([row["file"] for row in tables], ["ro1/table.csv"])
            self.assertEqual(tables[0]["sidecar"], "missing")
            self.assertEqual(tables[0]["columns"], 2)

    def test_output_files_skip_attested_directories_and_layout_files(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            for relative in ("ro1/a.json", "ro1/artifacts/generated/x.ttl", "ro4/artifacts/steps/1.jsonl.gz",
                             "ro3/artifacts/shapes.ttl", "ro1/.gitkeep", "ro1/a.json.sha256"):
                (root / relative).parent.mkdir(parents=True, exist_ok=True)
                (root / relative).write_text("x", encoding="utf-8")
            listed = {item["path"] for item in fin.output_files(root)}
            self.assertEqual(listed, {"ro1/a.json", "ro3/artifacts/shapes.ttl"})


class FigureAndSummaryTests(unittest.TestCase):
    def test_svg_is_well_formed_and_escapes_labels(self) -> None:
        svg = fin.bar_svg("A & B <title>", ["x < y", "plain"], [3, 0], colours=["#000", "#111"])
        root = ET.fromstring(svg)
        self.assertTrue(root.tag.endswith("svg"))
        self.assertIn("x &lt; y", svg)

    def test_figures_follow_the_evidence_that_exists(self) -> None:
        claims = [{"id": "C-A", "verdict": "supported"}, {"id": "C-B", "verdict": "pending"}]
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            self.assertEqual(set(fin.build_figures(root, claims)), {"claim_verdicts.svg"})
            (root / "ro4").mkdir()
            (root / "ro4" / "invariants.csv").write_text(
                "kind,seed,invariant,name,expected,steps,checked,violations\ninvariant,1,I01,x,y,10,10,2\n", encoding="utf-8"
            )
            (root / "ro3").mkdir()
            write_evidence(root / "ro3" / "metrics.json", study_id="E-RO3", observations={},
                           metrics={"per_operator_detection": {"CMP-NAME": {"rate": 1.0}}}, verdict_value="pending")
            self.assertEqual(
                set(fin.build_figures(root, claims)),
                {"claim_verdicts.svg", "ro4_invariant_violations.svg", "ro3_detection_by_operator.svg"},
            )

    def test_summary_markdown(self) -> None:
        self.assertIn("No evidence file", fin.summary_markdown("ro5", []))
        row = {"file": "ro1/x.json", "study_id": "E-RO1", "verdict": "supported", "limitations": 2,
               "schema_valid": True, "sidecar": "ok", "sha256": "a" * 64}
        text = fin.summary_markdown("ro1", [row])
        self.assertIn("`ro1/x.json`", text)
        self.assertIn("valid", text)


class StackIsolationTests(unittest.TestCase):
    """Each supporting study owns a stack, the way each objective does."""

    def test_each_study_has_its_own_project_suffix_and_ports(self) -> None:
        isolation, deployment = sup.ISOLATION_STACK, sup.DEPLOYMENT_STACK
        self.assertNotEqual(isolation.project, deployment.project)
        self.assertNotEqual(isolation.suffix, deployment.suffix)
        ro_ports = set()
        for offset in (0, 10, 20, 30, 40, 50):
            ro_ports |= {55432 + offset, 7300 + offset, 8100 + offset, 5100 + offset}
        for stack in (isolation, deployment):
            ports = {int(value) for value in stack.ports.values()}
            self.assertTrue(ro_ports.isdisjoint(ports), stack.key)
            self.assertNotIn(8000, ports)
            self.assertNotIn(7200, ports)
            self.assertTrue(all(name.endswith(stack.suffix) for name in stack.services.values()))
        self.assertTrue(
            {int(v) for v in isolation.ports.values()}.isdisjoint({int(v) for v in deployment.ports.values()})
        )

    def test_the_environment_points_every_client_at_the_studys_own_stack(self) -> None:
        stack = sup.ISOLATION_STACK
        overrides = sup.stack_overrides(stack)
        self.assertEqual(overrides["ARROWMAPPER_VALIDATION_MODE"], "1")
        self.assertEqual(overrides["ARROWMAPPER_VALIDATION_NAME_SUFFIX"], stack.suffix)
        self.assertEqual(overrides["ARROWMAPPER_VALIDATION_API_URL"], f"http://localhost:{stack.backend_port}")
        self.assertIn(str(stack.postgres_port), overrides["ARROWMAPPER_VALIDATION_DATABASE_URL"])
        self.assertTrue(overrides["ARROWMAPPER_VALIDATION_DATABASE_URL"].endswith("_test"))
        self.assertEqual(overrides["ARROWMAPPER_VALIDATION_BACKEND_CONTAINER"], stack.backend_container)

    def test_compose_targets_the_studys_own_project_and_profile(self) -> None:
        arguments = sup.compose(sup.DEPLOYMENT_STACK, "up", "-d")
        self.assertIn(sup.DEPLOYMENT_STACK.project, arguments)
        self.assertIn("--profile", arguments)
        self.assertIn("validation", arguments)
        self.assertIn(str(sup.COMPOSE_FILE), arguments)

    def test_a_reused_stack_is_only_honoured_where_a_study_allows_it(self) -> None:
        with mock.patch.dict(os.environ, {"ARROWMAPPER_SUPPORTING_REUSE_STACK": "1"}, clear=False):
            self.assertEqual(sup.apply_stack_environment(sup.ISOLATION_STACK, allow_reuse=True), {})
            applied = sup.apply_stack_environment(sup.DEPLOYMENT_STACK)
            self.assertEqual(applied["ARROWMAPPER_VALIDATION_NAME_SUFFIX"], sup.DEPLOYMENT_STACK.suffix)

    def test_health_and_images_are_read_per_service(self) -> None:
        def runner(command, timeout=0):
            return SimpleNamespace(
                returncode=0 if command[-1].endswith(("db_deploy", "graphdb_deploy")) else 1,
                stdout="healthy\n", stderr="",
            )

        health = sup.service_health(sup.DEPLOYMENT_STACK, runner)
        self.assertEqual(sorted(health.values()), ["healthy", "healthy", "missing", "missing"])
        images = sup.image_ids(sup.DEPLOYMENT_STACK, runner)
        self.assertEqual(sorted(images.values()), ["", "", "healthy", "healthy"])

    def test_provisioning_outcomes_follow_the_registered_markers(self) -> None:
        self.assertEqual(sup.classify_provisioning("x PCA RDL ontology loaded: 234 classes"), "loaded")
        self.assertEqual(
            sup.classify_provisioning(
                "PCA RDL ontology already loaded (234 classes)\nArrowMapper API started successfully."
            ),
            "already_loaded",
        )
        self.assertEqual(sup.classify_provisioning("PCA RDL ontology already loaded"), "not_seen")
        self.assertEqual(
            sup.classify_provisioning("GraphDB auto-provisioning failed: boom\nPCA RDL ontology loaded"),
            "failed",
        )
        self.assertEqual(sup.classify_provisioning(""), "not_seen")

    def test_a_forged_token_is_a_well_formed_three_part_jwt(self) -> None:
        claims = {"sub": "u", "exp": 1, "type": "access"}
        token = sup.mint_token(claims, "secret")
        header, payload, signature = token.split(".")
        self.assertTrue(all(part for part in (header, payload, signature)))
        self.assertNotEqual(signature, sup.mint_token(claims, "other").split(".")[2])


class ProbeAccountWriteTests(unittest.TestCase):
    """The registered cases that need state no endpoint creates, and their guards."""

    class Cursor:
        def __init__(self, rowcount: int) -> None:
            self.rowcount, self.statements = rowcount, []

        def __enter__(self):
            return self

        def __exit__(self, *_) -> bool:
            return False

        def execute(self, sql, parameters=()) -> None:
            self.statements.append((sql, parameters))

    class Connection:
        def __init__(self, rowcount: int = 1) -> None:
            self._cursor = ProbeAccountWriteTests.Cursor(rowcount)
            self.commits = self.rollbacks = 0

        def cursor(self):
            return self._cursor

        def commit(self) -> None:
            self.commits += 1

        def rollback(self) -> None:
            self.rollbacks += 1

    def test_only_the_studys_own_accounts_and_only_two_fields_can_change(self) -> None:
        connection = self.Connection()
        sup.update_probe_account(connection, "u-1", "supporting-probe-abc-", status="inactive")
        sql, parameters = connection._cursor.statements[0]
        self.assertIn('UPDATE "user" SET status = %s', sql)
        self.assertEqual(parameters, ("inactive", "u-1", "supporting-probe-abc-%"))
        self.assertEqual(connection.commits, 1)
        with self.assertRaises(ValueError):
            sup.update_probe_account(self.Connection(), "u-1", "prefix-", role="admin")
        with self.assertRaises(ValueError):
            sup.update_probe_account(self.Connection(), "u-1", "", status="inactive")
        with self.assertRaises(ValueError):
            sup.update_probe_account(self.Connection(), "u-1", "prefix-")

    def test_an_update_that_matched_the_wrong_number_of_rows_is_rolled_back(self) -> None:
        for rowcount in (0, 2):
            connection = self.Connection(rowcount)
            with self.assertRaises(RuntimeError):
                sup.update_probe_account(connection, "u-1", "prefix-", company_id="c-2")
            self.assertEqual((connection.commits, connection.rollbacks), (0, 1))


class RegisteredCaseTests(unittest.TestCase):
    CONFIG = json.loads((PACKAGE / "config" / "supporting_cases.yaml").read_text(encoding="utf-8"))

    def test_every_registered_case_has_an_implementation_and_the_reverse(self) -> None:
        cases.check_catalogue(self.CONFIG)
        self.assertEqual(len(self.CONFIG["cases"]), len(cases.HANDLERS))

    def test_the_catalogue_refuses_a_case_with_no_handler(self) -> None:
        unknown = {
            "id": "T99", "group": "g", "actor": "a", "probe": "p", "expectation": "e",
            "expected_status": [200], "expected_facts": {}, "registered_behaviour": False,
        }
        with self.assertRaises(RuntimeError):
            cases.check_catalogue({**self.CONFIG, "cases": [*self.CONFIG["cases"], unknown]})

    def test_the_catalogue_refuses_a_case_with_no_registered_behaviour_flag(self) -> None:
        first, *rest = self.CONFIG["cases"]
        stripped = {key: value for key, value in first.items() if key != "registered_behaviour"}
        with self.assertRaises(RuntimeError):
            cases.check_catalogue({**self.CONFIG, "cases": [stripped, *rest]})

    def test_the_registered_sets_cover_the_routes_the_probes_need(self) -> None:
        names = {str(item["name"]) for item in self.CONFIG["read_probes"]}
        self.assertIn("audit_by_document", names)
        self.assertEqual(set(self.CONFIG["scoped_rather_than_refused"]), {"audit_by_document"})
        self.assertEqual(set(self.CONFIG["blocked_statuses"]), {403, 404})
        self.assertEqual(self.CONFIG["pairs_per_seed"], 100)
        self.assertEqual({str(item["method"]) for item in self.CONFIG["write_probes"]}, {"PUT", "DELETE"})
        self.assertTrue(any("{document_id}" in item["path"] for item in self.CONFIG["document_routes"]))

    def test_a_case_agrees_only_when_its_status_and_every_registered_fact_match(self) -> None:
        spec = {
            "id": "T01", "group": "documents", "actor": "a", "probe": "p", "expectation": "e",
            "registered_behaviour": False, "expected_status": [404],
            "expected_facts": {"identical_to_absent_identifier": True},
        }
        agreeing = cases.judge(spec, cases.CaseOutcome(404, {"identical_to_absent_identifier": True}))
        self.assertTrue(agreeing["agrees"])
        wrong_status = cases.judge(spec, cases.CaseOutcome(200, {"identical_to_absent_identifier": True}))
        self.assertFalse(wrong_status["agrees"])
        disagreeing = cases.judge(spec, cases.CaseOutcome(404, {"identical_to_absent_identifier": False}))
        self.assertFalse(disagreeing["agrees"])
        self.assertEqual(disagreeing["facts_disagreeing"], {"identical_to_absent_identifier": False})
        unobserved = cases.judge(spec, cases.CaseOutcome(404, {}))
        self.assertFalse(unobserved["agrees"])
        self.assertEqual(unobserved["facts_not_observed"], ["identical_to_absent_identifier"])

    def test_a_case_with_no_registered_status_is_judged_on_its_facts_alone(self) -> None:
        spec = {
            "id": "T24", "group": "roles", "actor": "a", "probe": "p", "expectation": "e",
            "registered_behaviour": False, "expected_status": [],
            "expected_facts": {"all_document_routes_403": True},
        }
        self.assertTrue(cases.judge(spec, cases.CaseOutcome(None, {"all_document_routes_403": True}))["agrees"])

    def test_a_case_that_raises_is_reported_as_a_disagreement(self) -> None:
        config = {**self.CONFIG, "cases": [dict(self.CONFIG["cases"][0])]}
        fixture = SimpleNamespace(config=config)

        def explode(_):
            raise RuntimeError("boom")

        with mock.patch.dict(cases.HANDLERS, {"T01": explode}):
            rows = cases.run_registered_cases(fixture)
        self.assertFalse(rows[0]["agrees"])
        self.assertIn("boom", rows[0]["observed"]["error"])

    def test_a_saved_probe_section_carries_this_companys_own_internal_values(self) -> None:
        catalogue = cases.Catalogue(
            class_uri="urn:c", class_label="C", quality_uri="urn:q", quality_name="Q",
            quality_uom="urn:u", quality_uom_symbol="mm", activity_uri="urn:a", activity_name="A",
        )
        section_b = cases.company_section(catalogue, "B")
        section_c = cases.company_section(catalogue, "C")
        quality = section_b["qualities"][0]
        self.assertEqual(section_b["pcaClass"]["pcaUri"], "urn:c")
        self.assertEqual(quality["pcaUri"], "urn:q")
        for field in ("internalName", "internalUri", "internalUnit", "dataType"):
            self.assertTrue(quality[field], field)
        self.assertNotEqual(quality["internalName"], section_c["qualities"][0]["internalName"])


class TenantIsolationTests(unittest.TestCase):
    CONFIG = json.loads((PACKAGE / "config" / "supporting_cases.yaml").read_text(encoding="utf-8"))

    class Client:
        """A stand-in application: refuses everything, or leaks, or discloses existence."""

        def __init__(self, leak=False, discloses=False):
            self.leak, self.discloses = leak, discloses

        def send(self, method, path, *, payload=None, timeout=None):
            if "/audit" in path:
                return {"status": 200, "body": {"logs": []}}
            if self.leak and method == "GET" and "documents/" in path:
                return {"status": 200, "body": {"document_id": "x"}}
            if self.discloses and "d-" not in path:
                return {"status": 403, "body": {"detail": "forbidden"}}
            return {"status": 404, "body": {"detail": "Document not found"}}

    def run_seed(self, pairs=12, **flags):
        clients = {name: self.Client(**flags) for name in ("Company A", "Company B", "Company C")}
        owned = {name: {"document_id": f"d-{name}", "version_id": f"v-{name}"} for name in clients}
        return iso.run_seed(5, pairs, clients, owned, self.CONFIG)

    def test_a_faithful_application_blocks_every_probe_without_disclosing(self) -> None:
        observations = self.run_seed()
        self.assertEqual(len(observations), 24)
        self.assertTrue(all(item["blocked"] for item in observations))
        self.assertFalse(any(item["discloses_existence"] for item in observations))
        self.assertEqual({item["kind"] for item in observations}, {"read", "write"})
        self.assertFalse(any(item["server_error"] or item["rate_limited"] for item in observations))

    def test_a_leak_is_detected(self) -> None:
        self.assertTrue(any(not item["blocked"] for item in self.run_seed(leak=True)))

    def test_a_refusal_that_tells_the_two_identifiers_apart_is_detected(self) -> None:
        self.assertTrue(any(item["discloses_existence"] for item in self.run_seed(discloses=True)))

    def test_probes_are_reproducible_from_the_seed(self) -> None:
        first, second = self.run_seed(), self.run_seed()
        self.assertEqual([(i["attacker"], i["victim"], i["probe"]) for i in first],
                         [(i["attacker"], i["victim"], i["probe"]) for i in second])

    def test_ten_supporting_seeds_and_the_registered_population(self) -> None:
        self.assertEqual(len(iso.supporting_seeds()), 10)
        self.assertEqual(self.CONFIG["pairs_per_seed"] * len(iso.supporting_seeds()), 1000)


class TenantIsolationVerdictTests(unittest.TestCase):
    AVAILABLE = {
        "owner_reads": {"Company A": 200, "Company B": 200},
        "version_chain_lengths": {"Company A": 1, "Company B": 1},
        "comparison_carve_out_status": 200,
    }

    def probe(self, **overrides):
        return {
            "seed": 1, "pair": 0, "kind": "read", "probe": "document", "attacker": "Company A",
            "victim": "Company B", "method": "GET", "status": 404, "blocked": True,
            "absent_identifier_status": 404, "discloses_existence": False,
            "server_error": False, "rate_limited": False, **overrides,
        }

    def case(self, case_id="T01", **overrides):
        row = {
            "case_id": case_id, "group": "g", "actor": "a", "probe": "p", "expectation": "e",
            "registered_behaviour": False, "expected_status": [404], "status": 404,
            "status_agrees": True, "facts": {}, "facts_not_observed": [], "facts_disagreeing": {},
            "agrees": True, "observed": {},
        }
        return {**row, **overrides}

    def population(self):
        return [self.probe(), self.probe(kind="write")]

    def cases(self):
        return [
            self.case("T01", facts={"victim_version_chain_unchanged": True, "victim_document_active": True}),
            self.case("T24", expected_status=[], facts={"all_document_routes_403": True}),
        ]

    def verdict(self, observations=None, case_rows=None, availability=None, registered_pairs=1):
        return iso.judge(
            observations if observations is not None else self.population(),
            case_rows if case_rows is not None else self.cases(),
            availability or self.AVAILABLE,
            pairs=1, registered_pairs=registered_pairs,
        )

    def test_a_complete_faithful_run_is_supported(self) -> None:
        verdict, metrics = self.verdict()
        self.assertEqual(verdict, "supported")
        self.assertEqual(metrics["cross_tenant_reads"]["rate"], 1.0)
        self.assertEqual(metrics["leaks"], 0)
        self.assertIsNotNone(metrics["cross_tenant_reads"]["wilson_95"])
        self.assertTrue(metrics["administrator_refused_by_document_routes"])

    def test_a_shortened_run_is_pending(self) -> None:
        self.assertEqual(self.verdict(registered_pairs=10)[0], "pending")

    def test_a_run_with_no_registered_cases_is_pending_not_failed(self) -> None:
        verdict, metrics = self.verdict(case_rows=[])
        self.assertEqual(verdict, "pending")
        self.assertIsNone(metrics["administrator_refused_by_document_routes"])

    def test_a_leak_a_disclosure_or_a_server_error_is_not_supported(self) -> None:
        for broken in ({"blocked": False}, {"discloses_existence": True}, {"server_error": True, "status": 500}):
            self.assertEqual(self.verdict([self.probe(**broken)])[0], "not_supported", broken)

    def test_a_rate_limited_probe_is_neither_a_leak_nor_a_blocked_probe(self) -> None:
        observations = [self.probe(blocked=False, rate_limited=True, status=429), *self.population()]
        verdict, metrics = self.verdict(observations)
        self.assertEqual(verdict, "supported")
        self.assertEqual(metrics["leaks"], 0)
        self.assertEqual(metrics["rate_limiter_firings"], 1)
        self.assertEqual(metrics["cross_tenant_reads"]["judged"], 1)

    def test_a_failed_registered_case_fails_the_claim(self) -> None:
        rows = [*self.cases(), self.case("T13", agrees=False, status=422)]
        verdict, metrics = self.verdict(case_rows=rows)
        self.assertEqual(verdict, "not_supported")
        self.assertEqual(metrics["registered_cases_disagreeing"], ["T13"])

    def test_a_registered_behaviour_case_is_reported_and_does_not_move_the_verdict(self) -> None:
        rows = [*self.cases(), self.case("T23", registered_behaviour=True, agrees=False, observed={"users": 10})]
        verdict, metrics = self.verdict(case_rows=rows)
        self.assertEqual(verdict, "supported")
        self.assertEqual(metrics["registered_behaviour_cases_disagreeing"], ["T23"])
        self.assertEqual(metrics["registered_behaviour_counts"]["T23"], {"users": 10})
        self.assertEqual(metrics["registered_case_agreement"], 1.0)

    def test_losing_availability_or_the_administrator_boundary_fails_the_claim(self) -> None:
        no_owner_read = {**self.AVAILABLE, "owner_reads": {"Company A": 404}}
        self.assertEqual(self.verdict(availability=no_owner_read)[0], "not_supported")
        no_carve_out = {**self.AVAILABLE, "comparison_carve_out_status": 404}
        self.assertEqual(self.verdict(availability=no_carve_out)[0], "not_supported")
        rows = [
            self.case("T01"),
            self.case("T24", expected_status=[], facts={"all_document_routes_403": False}, agrees=False),
        ]
        self.assertEqual(self.verdict(case_rows=rows)[0], "not_supported")

    def test_a_victim_document_that_changed_fails_the_claim(self) -> None:
        rows = [
            self.case("T07", facts={"victim_version_chain_unchanged": False, "victim_document_active": True}),
            self.case("T24", expected_status=[], facts={"all_document_routes_403": True}),
        ]
        verdict, metrics = self.verdict(case_rows=rows)
        self.assertEqual(verdict, "not_supported")
        self.assertFalse(metrics["victim_state_unchanged_after_refused_writes"])


class DeploymentTests(unittest.TestCase):
    def cycle(self, kind, healthy=4, provisioning="loaded", digest="abc", up=0, built=False):
        return {"kind": kind, "up_exit_code": up, "services_healthy": healthy, "provisioning": provisioning,
                "functional": {"classes_sha256": digest} if digest else {}, "seconds_to_healthy": 60.0,
                "built": built, "images": {}}

    def good(self):
        return (
            [self.cycle("clean", built=True)] + [self.cycle("clean") for _ in range(9)]
            + [self.cycle("restart", provisioning="already_loaded") for _ in range(10)]
        )

    def test_verdicts(self) -> None:
        good = self.good()
        self.assertEqual(dep.judge(good, 10)[0], "supported")
        self.assertEqual(dep.judge(good[:3] + good[10:13], 3)[0], "pending")
        bad_service = [dict(c) for c in good]
        bad_service[4]["services_healthy"] = 3
        self.assertEqual(dep.judge(bad_service, 10)[0], "not_supported")
        no_ontology = [dict(c) for c in good]
        no_ontology[2]["provisioning"] = "failed"
        self.assertEqual(dep.judge(no_ontology, 10)[0], "not_supported")
        disagree = [dict(c) for c in good]
        disagree[5]["functional"] = {"classes_sha256": "different"}
        verdict, metrics = dep.judge(disagree, 10)
        self.assertEqual(verdict, "not_supported")
        self.assertFalse(metrics["functional_outputs_agree_across_clean_runs"])
        a_restart_that_changed_the_output = [dict(c) for c in good]
        a_restart_that_changed_the_output[12]["functional"] = {"classes_sha256": "other"}
        self.assertEqual(dep.judge(a_restart_that_changed_the_output, 10)[0], "not_supported")

    def test_a_clean_run_must_load_and_a_restart_must_find_it_loaded(self) -> None:
        swapped = [self.cycle("clean", provisioning="already_loaded")] + [self.cycle("restart", provisioning="loaded")]
        self.assertEqual(dep.judge(swapped, 1)[0], "not_supported")

    def test_the_building_run_is_timed_separately_from_the_rest(self) -> None:
        cycles = self.good()
        cycles[0]["seconds_to_healthy"] = 900.0
        _, metrics = dep.judge(cycles, 10)
        self.assertEqual(metrics["seconds_to_healthy_including_build"], [900.0])
        self.assertEqual(metrics["seconds_to_healthy_clean"]["count"], 9)
        self.assertEqual(metrics["seconds_to_healthy_clean"]["median"], 60.0)

    def test_the_provisioning_outcomes_of_each_mode_are_reported(self) -> None:
        _, metrics = dep.judge(self.good(), 10)
        self.assertEqual(metrics["provisioning_outcomes"], {"clean": ["loaded"], "restart": ["already_loaded"]})


class RegistryTests(unittest.TestCase):
    def test_every_study_script_is_registered_for_a_resumed_run(self) -> None:
        for path in PACKAGE.glob("*.py"):
            if re.match(r"(ro[1-5]|supporting)_", path.name):
                self.assertIn(path.name, SCRIPT_OUTPUTS, f"{path.name} is not in SCRIPT_OUTPUTS")

    def test_registered_outputs_match_the_planned_outputs_of_each_study(self) -> None:
        prereg = json.loads((PACKAGE / "config" / "preregistration.yaml").read_text(encoding="utf-8"))
        for study in prereg["studies"]:
            if study["id"] not in {"E-RO4", "E-SUPPORTING"}:
                continue
            prefix = "ro4/" if study["id"] == "E-RO4" else "supporting/"
            planned = {path[len(prefix):] for path in study["planned_outputs"] if path.startswith(prefix)}
            registered = {
                path for name, paths in SCRIPT_OUTPUTS.items()
                if name.startswith("ro4_" if prefix == "ro4/" else "supporting_")
                for path in paths if not path.startswith("artifacts")
            }
            self.assertEqual(planned, registered, study["id"])

    def test_the_resumed_ro4_steps_declare_what_they_read(self) -> None:
        self.assertIn("artifacts/steps", SCRIPT_REQUIRES["ro4_invariants.py"])
        self.assertNotIn("ro4_verdict.py", SCRIPT_REQUIRES)
        self.assertNotIn("ro4_verdict.py", SCRIPT_OUTPUTS)

    def test_clearing_supporting_never_touches_the_traceability_files(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            directory = root / "supporting"
            directory.mkdir()
            for name in ("claim_traceability.json", "toolchain.json", "tenant_isolation.json",
                         "tenant_isolation.json.sha256", "single_command_deployment.json"):
                (directory / name).write_text("x", encoding="utf-8")
            clear_ro_output("supporting", outputs_root=root)
            self.assertEqual(sorted(path.name for path in directory.iterdir()), ["claim_traceability.json", "toolchain.json"])

    def test_the_concurrency_study_clears_both_partials(self) -> None:
        self.assertEqual(
            set(SCRIPT_OUTPUTS["ro4_concurrent_save.py"]),
            {"concurrent_saves.json", "artifacts/concurrent_single.json", "artifacts/concurrent_multi.json"},
        )


class RunnerTests(unittest.TestCase):
    text = RUNNER.read_text(encoding="utf-8")

    def test_it_uses_lf_line_endings_as_gitattributes_requires(self) -> None:
        self.assertNotIn(b"\r\n", RUNNER.read_bytes())

    def test_it_parses(self) -> None:
        bash = shutil.which("bash")
        if not bash:
            self.skipTest("bash is not available")
        result = subprocess.run([bash, "-n", str(RUNNER)], stdin=subprocess.DEVNULL, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_orders_and_declared_scripts_exist(self) -> None:
        for order in ("RO4_ORDER", "RO5_ORDER", "SUPPORTING_ORDER"):
            block = re.search(rf"{order}=\((.*?)\)", self.text, re.S).group(1).split()
            for name in block:
                self.assertTrue((PACKAGE / name).is_file(), name)
        self.assertIn("for declared_ro in RO1 RO2 RO3 RO4 RO5 SUPPORTING", self.text)
        self.assertIn("for ro in ro1 ro2 ro3 ro4 ro5 supporting", self.text)

    def test_the_multi_worker_override_is_wired_in(self) -> None:
        self.assertIn("docker-compose.validation.ro4-workers.yml", self.text)
        self.assertIn("COMPOSE_ARGS_MULTI", self.text)
        self.assertIn("run_ro4_concurrency", self.text)
        self.assertIn("--mode single", self.text)
        self.assertIn("--mode multi", self.text)
        self.assertIn("--force-recreate", self.text)
        self.assertIn("ARROWMAPPER_RO4_BACKEND_WORKERS", self.text)

    def test_the_studies_that_own_a_stack_run_after_the_shared_one_is_removed(self) -> None:
        self.assertLess(
            self.text.index("DEFERRED+=(\"$study\")"), self.text.index("Removing the shared validation stack"),
        )
        self.assertIn("NEEDS_STACK", self.text)
        self.assertIn("owns_its_stack", self.text)
        own_stack = re.search(r"SUPPORTING_OWN_STACK=\((.*?)\)", self.text, re.S).group(1).split()
        order = re.search(r"SUPPORTING_ORDER=\((.*?)\)", self.text, re.S).group(1).split()
        # Both supporting studies start their own stack, so neither may rely on the
        # shared one and both must be deferred until after it is removed.
        self.assertEqual(sorted(own_stack), sorted(order))

    def test_each_supporting_study_can_be_selected_on_its_own(self) -> None:
        self.assertIn("supporting-isolation)", self.text)
        self.assertIn("supporting-deploy|supporting-deployment)", self.text)
        self.assertIn('SELECTED_SUPPORTING_STUDY="supporting_tenant_isolation.py"', self.text)
        self.assertIn('SELECTED_SUPPORTING_STUDY="supporting_single_command_deployment.py"', self.text)
        self.assertIn('--only "$SELECTED_SUPPORTING_STUDY"', self.text)
        self.assertIn("--strict-claim C-TENANT-ISOLATION", self.text)
        self.assertIn("--strict-claim C-SINGLE-COMMAND", self.text)

    def test_the_final_manifest_is_written_on_both_paths(self) -> None:
        self.assertEqual(self.text.count("finalize_outputs.py"), 3)   # two calls and the usage note

    def test_the_matrix_is_generated_last_over_the_frozen_evidence(self) -> None:
        # Decision D10: a matrix generated before the finaliser records a state the
        # frozen evidence no longer supports, so the last traceability call follows it.
        finalise = [index for index in range(len(self.text)) if self.text.startswith("finalize_outputs.py", index)]
        matrix = [index for index in range(len(self.text)) if self.text.startswith("claim_traceability.py", index)]
        self.assertTrue(finalise and matrix)
        self.assertGreater(max(matrix), max(finalise))

    def test_the_override_requests_four_workers_on_the_backend_service(self) -> None:
        override = (PACKAGE.parent / "docker-compose.validation.ro4-workers.yml").read_text(encoding="utf-8")
        self.assertIn("backend:", override)
        self.assertIn('"--workers", "4"', override)


class LoadRetryCountTests(unittest.TestCase):
    """The plan's one open code item: a retried ontology load has to leave a trace."""

    def client(self, statuses):
        from validation.common.ro1_api import Ro1ApiClient

        client = object.__new__(Ro1ApiClient)
        replies = iter(statuses)

        class Session:
            def post(self, *args, **kwargs):
                code = next(replies)
                return SimpleNamespace(status_code=code, text="", json=lambda: {"loaded": True})

        client.api_url, client.timeout, client.session = "http://localhost:8100", 5.0, Session()
        client.unexpected_401_count = client.load_count = client.load_retry_count = 0
        client.token = "t"
        client._ensure_authenticated = lambda: None
        client._headers = lambda: {}
        client._try_token_refresh = lambda: True
        return client

    def load(self, client):
        with tempfile.TemporaryDirectory() as raw:
            path = Path(raw) / "x.ttl"
            path.write_text("# an empty ontology file", encoding="utf-8")
            with mock.patch("validation.common.ro1_api.time.sleep"):
                return client.load_file(path, named_graph="urn:g", source="s")

    def test_a_load_that_succeeds_at_once_records_no_retry(self) -> None:
        client = self.client([200])
        self.load(client)
        self.assertEqual((client.load_count, client.load_retry_count), (1, 0))

    def test_a_load_that_needed_three_attempts_records_two_retries(self) -> None:
        client = self.client([500, 500, 200])
        self.load(client)
        self.assertEqual((client.load_count, client.load_retry_count), (1, 2))

    def test_an_expired_token_is_a_counted_retry_too(self) -> None:
        client = self.client([401, 200])
        self.load(client)
        self.assertEqual((client.load_count, client.load_retry_count, client.unexpected_401_count), (1, 1, 1))

    def test_the_counts_reach_the_evidence_of_the_studies_that_load(self) -> None:
        for name in ("ro1_all_class_roundtrip.py", "ro2_selection_correctness.py", "ro3_metamorphic_relations.py"):
            text = (PACKAGE / name).read_text(encoding="utf-8")
            self.assertIn("api_load_retry_count", text, name)
            self.assertIn("api_load_count", text, name)


class SupportingRegistrationTests(unittest.TestCase):
    CLAIMS = json.loads((PACKAGE / "config" / "claims.yaml").read_text(encoding="utf-8"))["claims"]
    PREREG = json.loads((PACKAGE / "config" / "preregistration.yaml").read_text(encoding="utf-8"))

    def claim(self, claim_id: str) -> dict:
        return next(item for item in self.CLAIMS if item["id"] == claim_id)

    def test_supporting_claims_cite_the_files_the_studies_write(self) -> None:
        evidence = {claim["id"]: set(claim["evidence_files"]) for claim in self.CLAIMS}
        self.assertIn("supporting/tenant_isolation.json", evidence["C-TENANT-ISOLATION"])
        self.assertIn("supporting/single_command_deployment.json", evidence["C-SINGLE-COMMAND"])
        # Isolation after every RO4 transition is invariant 7's evidence, so the claim
        # stays pending until RO4 has run however well its own probes went.
        self.assertIn("ro4/invariants.csv", evidence["C-TENANT-ISOLATION"])

    def test_both_supporting_claims_register_why_they_answer_no_rq_clause(self) -> None:
        for claim_id in ("C-TENANT-ISOLATION", "C-SINGLE-COMMAND"):
            claim = self.claim(claim_id)
            self.assertEqual(claim["rq_clause_ids"], [], claim_id)
            self.assertIn("No RQ clause", claim["rq_clause_note"], claim_id)
        self.assertIn("No requirement identifier", self.claim("C-SINGLE-COMMAND")["requirements_note"])

    def test_the_registered_case_catalogue_is_listed_as_an_input_without_a_hash(self) -> None:
        study = next(item for item in self.PREREG["studies"] if item["id"] == "E-SUPPORTING")
        listed = {item["path"]: item for item in study["inputs"]}
        path = "Evaluation/validation/config/supporting_cases.yaml"
        self.assertIn(path, listed)
        self.assertNotIn("sha256", listed[path], "the catalogue changes during development and is not pinned")
        self.assertEqual(sup.verify_supporting_config_hashes(), [])

    def test_a_tampered_catalogue_refuses_the_run(self) -> None:
        with mock.patch.object(sup, "registered_study", return_value={
            "inputs": [{
                "path": "Evaluation/validation/config/supporting_cases.yaml", "sha256": "0" * 64,
            }],
        }):
            with self.assertRaises(RuntimeError):
                sup.verify_supporting_config_hashes()

    def test_a_study_that_pins_nothing_runs_and_checks_nothing(self) -> None:
        with mock.patch.object(sup, "registered_study", return_value={"inputs": []}):
            self.assertEqual(sup.verify_supporting_config_hashes(), [])

    def test_the_decisions_of_the_plan_are_registered_with_the_cases(self) -> None:
        decisions = json.loads(
            (PACKAGE / "config" / "supporting_cases.yaml").read_text(encoding="utf-8")
        )["frozen_decisions"]
        self.assertEqual(sorted(decisions)[:3], ["D1", "D10", "D11"])
        self.assertEqual(len(decisions), 11)
        self.assertTrue(all(str(text).strip() for text in decisions.values()))


class ClaimNoteTests(unittest.TestCase):
    """An empty cell in the matrix must be a registered decision, not an omission."""

    def configs(self) -> tuple[dict, dict, dict, dict]:
        config_root = PACKAGE / "config"
        return tuple(
            json.loads((config_root / name).read_text(encoding="utf-8"))
            for name in ("claims.yaml", "preregistration.yaml", "seeds.yaml", "environment.yaml")
        )

    def test_the_registered_configuration_passes_validation(self) -> None:
        self.assertEqual(trace.validate_configs(*self.configs()), [])

    def test_an_empty_clause_or_requirement_list_without_a_reason_is_a_config_error(self) -> None:
        claims, prereg, seeds, environment = self.configs()
        for field in ("rq_clause_note", "requirements_note"):
            patched = json.loads(json.dumps(claims))
            claim = next(item for item in patched["claims"] if item["id"] == "C-SINGLE-COMMAND")
            claim.pop(field)
            errors = trace.validate_configs(patched, prereg, seeds, environment)
            self.assertTrue(any(field in error for error in errors), field)

    def test_the_matrix_prints_the_reason_where_the_cell_would_be_empty(self) -> None:
        claims, _, _, _ = self.configs()
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            report = trace.build_report(claims, root)
            path = root / "matrix.md"
            trace.write_markdown(path, report)
            text = path.read_text(encoding="utf-8")
        self.assertIn("| RQ clause |", text)
        self.assertIn("No RQ clause: tenant isolation is a property", text)
        self.assertIn("No requirement identifier", text)

    def test_strict_can_be_narrowed_to_one_studys_claim(self) -> None:
        rows = [
            {"claim_id": "C-TENANT-ISOLATION", "ro": ["supporting"]},
            {"claim_id": "C-SINGLE-COMMAND", "ro": ["supporting"]},
            {"claim_id": "C-RQ-DEFINE", "ro": ["RO1"]},
        ]
        scoped = trace.scope_rows(rows, ["SUPPORTING"], ["C-SINGLE-COMMAND"])
        self.assertEqual([row["claim_id"] for row in scoped], ["C-SINGLE-COMMAND"])
        self.assertEqual(len(trace.scope_rows(rows, ["SUPPORTING"], None)), 2)
        self.assertEqual(len(trace.scope_rows(rows, None, None)), 3)


if __name__ == "__main__":
    unittest.main()
