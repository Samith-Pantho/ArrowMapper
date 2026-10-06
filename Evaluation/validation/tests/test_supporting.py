"""Tests for the supporting studies, the finaliser, the runner wiring and the registry."""

from __future__ import annotations

import csv
import hashlib
import json
import random
import re
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from validation import finalize_outputs as fin
from validation import supporting_single_command_deployment as dep
from validation import supporting_tenant_isolation as iso
from validation.clear_ro_outputs import SCRIPT_OUTPUTS, SCRIPT_REQUIRES, clear_ro_output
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


class DeploymentTests(unittest.TestCase):
    def test_the_deployment_project_is_isolated_from_every_other_stack(self) -> None:
        env = dep.environment()
        self.assertEqual(env["ARROWMAPPER_VALIDATION_NAME_SUFFIX"], "_deploy")
        taken = set()
        for offset in (0, 10, 20, 30, 40, 50, 60):
            taken |= {55432 + offset, 7300 + offset, 8100 + offset, 5100 + offset}
        self.assertTrue(taken.isdisjoint({int(value) for value in dep.PORTS.values()}))
        arguments = dep.compose("up", "-d")
        self.assertIn(dep.PROJECT, arguments)
        self.assertIn("--profile", arguments)
        self.assertNotIn("8000", " ".join(dep.PORTS.values()))
        self.assertTrue(all(name.endswith("_deploy") for name in dep.SERVICES.values()))

    def test_provisioning_outcomes_follow_the_registered_markers(self) -> None:
        self.assertEqual(dep.classify_provisioning("x PCA RDL ontology loaded: 234 classes"), "loaded")
        self.assertEqual(
            dep.classify_provisioning("PCA RDL ontology already loaded (234 classes)\nArrowMapper API started successfully."),
            "already_loaded",
        )
        self.assertEqual(dep.classify_provisioning("PCA RDL ontology already loaded"), "not_seen")
        self.assertEqual(dep.classify_provisioning("GraphDB auto-provisioning failed: boom\nPCA RDL ontology loaded"), "failed")
        self.assertEqual(dep.classify_provisioning(""), "not_seen")

    def test_health_and_images_are_read_per_service(self) -> None:
        runner = lambda command, timeout=0: SimpleNamespace(
            returncode=0 if command[-1].endswith(("db_deploy", "graphdb_deploy")) else 1,
            stdout="healthy\n", stderr="")
        health = dep.service_health(runner)
        self.assertEqual(sorted(health.values()), ["healthy", "healthy", "missing", "missing"])

    def cycle(self, kind, healthy=4, provisioning="loaded", digest="abc", up=0):
        return {"kind": kind, "up_exit_code": up, "services_healthy": healthy, "provisioning": provisioning,
                "functional": {"classes_sha256": digest} if digest else {}, "seconds_to_healthy": 60.0, "images": {}}

    def test_verdicts(self) -> None:
        good = [self.cycle("clean") for _ in range(10)] + [self.cycle("restart", provisioning="already_loaded") for _ in range(10)]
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


class TenantIsolationTests(unittest.TestCase):
    class Client:
        def __init__(self, leak=False, discloses=False):
            self.leak, self.discloses = leak, discloses

        def _api_request(self, method, path, **kwargs):
            def response(status, body):
                return SimpleNamespace(status_code=status, content=b"x", json=lambda: body)

            if "/audit" in path:
                return response(200, {"logs": []})
            if self.leak and method == "GET" and "documents/" in path:
                return response(200, {"document_id": "x"})
            if self.discloses and "-" not in path.split("/")[4:5][0]:
                return response(403, {"detail": "forbidden"})
            return response(404, {"detail": "Document not found"})

    def run_seed(self, **flags):
        clients = {name: self.Client(**flags) for name in ("Company A", "Company B", "Company C")}
        owned = {name: {"document_id": f"d-{name}", "version_id": f"v-{name}"} for name in clients}
        return iso.run_seed(5, 12, clients, owned)

    def test_a_faithful_application_blocks_every_probe_without_disclosing(self) -> None:
        observations = self.run_seed()
        self.assertEqual(len(observations), 24)
        self.assertTrue(all(item["blocked"] for item in observations))
        self.assertFalse(any(item["discloses_existence"] for item in observations))
        self.assertEqual({item["kind"] for item in observations}, {"read", "write"})

    def test_a_leak_is_detected(self) -> None:
        observations = self.run_seed(leak=True)
        self.assertTrue(any(not item["blocked"] for item in observations))

    def test_probes_are_reproducible_from_the_seed(self) -> None:
        first, second = self.run_seed(), self.run_seed()
        self.assertEqual([(i["attacker"], i["victim"], i["probe"]) for i in first],
                         [(i["attacker"], i["victim"], i["probe"]) for i in second])

    def test_ten_supporting_seeds_are_registered(self) -> None:
        self.assertEqual(len(iso.supporting_seeds()), 10)
        self.assertEqual(iso.PAIRS_PER_SEED * 10, 1000)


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
        self.assertIn("invariants.csv", SCRIPT_REQUIRES["ro4_verdict.py"])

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

    def test_deployment_runs_after_the_shared_stack_is_removed(self) -> None:
        self.assertLess(
            self.text.index("DEFERRED+=(\"$study\")"), self.text.index("Removing the shared validation stack"),
        )
        self.assertIn("NEEDS_STACK", self.text)

    def test_the_final_manifest_is_written_on_both_paths(self) -> None:
        self.assertEqual(self.text.count("finalize_outputs.py"), 3)   # two calls and the usage note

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
    def test_supporting_claims_cite_the_files_the_studies_write(self) -> None:
        claims = json.loads((PACKAGE / "config" / "claims.yaml").read_text(encoding="utf-8"))["claims"]
        evidence = {claim["id"]: set(claim["evidence_files"]) for claim in claims}
        self.assertIn("supporting/tenant_isolation.json", evidence["C-TENANT-ISOLATION"])
        self.assertIn("supporting/single_command_deployment.json", evidence["C-SINGLE-COMMAND"])


if __name__ == "__main__":
    unittest.main()
