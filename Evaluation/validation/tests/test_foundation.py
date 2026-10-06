from __future__ import annotations

import json
import copy
import shutil
import sys
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
EVALUATION_ROOT = PACKAGE_ROOT.parent
REPO_ROOT = EVALUATION_ROOT.parent
TEST_WORK_ROOT = PACKAGE_ROOT / "tests" / "_work"
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.claim_traceability import (
    build_report,
    load_config,
    validate_configs,
    validate_evidence_study_ids,
)
from validation.clear_ro_outputs import SCRIPT_OUTPUTS, clear_ro_output, missing_prerequisites
from validation.clear_validation_graphs import clear_custom_graphs, custom_graphs
from validation.common.evidence import (
    evidence_write_retries,
    replace_with_retry,
    sha256_file,
    verify_manifest,
    write_evidence,
)
from validation.common.generators import SeedBook, derive_seed, stable_sample
from validation.common.metrics import BinaryClassification, coverage, median_and_iqr, verdict, wilson_interval
from validation.common.test_database import UnsafeEvaluationDatabase, require_test_database, validate_test_database_url
from validation.seed_test_data import ValidationSeedError, load_fixture_config, validate_validation_api_url


@contextmanager
def workspace(name: str):
    path = TEST_WORK_ROOT / name
    shutil.rmtree(path, ignore_errors=True)
    path.mkdir(parents=True)
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


class GeneratorTests(unittest.TestCase):
    def test_stable_sample_is_independent_of_input_order(self) -> None:
        expected = stable_sample(["c", "a", "b", "d"], 3, 42)
        self.assertEqual(expected, stable_sample(["d", "b", "a", "c"], 3, 42))

    def test_derived_seeds_are_stable_and_namespaced(self) -> None:
        self.assertEqual(derive_seed(12, "ro1", 0), derive_seed(12, "ro1", 0))
        self.assertNotEqual(derive_seed(12, "ro1", 0), derive_seed(12, "ro2", 0))

    def test_registered_seeds_are_unique(self) -> None:
        book = SeedBook.from_file(PACKAGE_ROOT / "config" / "seeds.yaml")
        flattened = [seed for group in book.groups.values() for seed in group]
        self.assertEqual(len(flattened), len(set(flattened)))
        self.assertTrue(all(len(seeds) == 10 for seeds in book.groups.values()))


class EvidenceWriteRetryTests(unittest.TestCase):
    def test_atomic_replace_retries_transient_file_locks(self) -> None:
        with (
            mock.patch("validation.common.evidence.os.replace", side_effect=[PermissionError, PermissionError, None]) as replace,
            mock.patch("validation.common.evidence.time.sleep") as sleep,
        ):
            replace_with_retry(Path("temporary"), Path("destination"), retries=2)
        self.assertEqual(replace.call_count, 3)
        self.assertEqual(sleep.call_count, 2)

    def test_retry_count_can_be_set_by_environment(self) -> None:
        with mock.patch.dict("os.environ", {"ARROWMAPPER_EVIDENCE_WRITE_RETRIES": "7"}):
            self.assertEqual(evidence_write_retries(), 7)

    def test_negative_retry_count_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            evidence_write_retries(-1)


class MetricTests(unittest.TestCase):
    def test_binary_metrics(self) -> None:
        matrix = BinaryClassification(true_positive=8, false_positive=2, false_negative=2, true_negative=8)
        self.assertEqual(matrix.precision, 0.8)
        self.assertEqual(matrix.recall, 0.8)
        self.assertEqual(matrix.false_positive_rate, 0.2)
        self.assertEqual(matrix.accuracy, 0.8)

    def test_wilson_interval_contains_observed_rate(self) -> None:
        lower, upper = wilson_interval(27, 30)
        self.assertLess(lower, 0.9)
        self.assertGreater(upper, 0.9)

    def test_summary_and_coverage(self) -> None:
        summary = median_and_iqr([1, 2, 3, 4])
        self.assertEqual(summary["median"], 2.5)
        self.assertEqual(summary["iqr"], 1.5)
        result = coverage(["a", "b", "outside"], ["a", "b", "c"])
        self.assertEqual(result["missing"], ["c"])
        self.assertEqual(result["outside_population"], ["outside"])

    def test_verdict_vocabulary(self) -> None:
        self.assertEqual(verdict([True, True]), "supported")
        self.assertEqual(verdict([True, False]), "partially_supported")
        self.assertEqual(verdict([False, False]), "not_supported")
        self.assertEqual(verdict([]), "out_of_scope")


class EvidenceTests(unittest.TestCase):
    def test_manifest_detects_a_changed_input(self) -> None:
        with workspace("manifest_change") as root:
            source = root / "input.txt"
            source.write_text("original", encoding="utf-8")
            manifest = root / "manifest.sha256"
            manifest.write_text(f"{sha256_file(source)}  input.txt\n", encoding="utf-8")
            self.assertTrue(verify_manifest(manifest, root)["valid"])
            source.write_text("changed", encoding="utf-8")
            self.assertFalse(verify_manifest(manifest, root)["valid"])

    def test_manifest_rejects_repository_escape(self) -> None:
        with workspace("manifest_escape") as root:
            manifest = root / "manifest.sha256"
            manifest.write_text(f"{'0' * 64}  ../outside.txt\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                verify_manifest(manifest, root)

    def test_evidence_writer_adds_provenance_and_checksum(self) -> None:
        with workspace("evidence") as root:
            destination = root / "result.json"
            write_evidence(
                destination,
                study_id="E-TEST",
                observations=[{"case": 1}],
                metrics={"rate": 1.0},
                verdict_value="supported",
                seeds=[42],
                limitations=["synthetic"],
            )
            payload = json.loads(destination.read_text(encoding="utf-8"))
            self.assertEqual(payload["provenance"]["seeds"], [42])
            self.assertEqual(payload["verdict"], "supported")
            checksum = destination.with_suffix(".json.sha256").read_text(encoding="utf-8")
            self.assertTrue(checksum.startswith(sha256_file(destination)))


class SelectedRoCleanupTests(unittest.TestCase):
    def test_removes_only_selected_ro_outputs_and_preserves_gitkeep(self) -> None:
        with workspace("selected_ro_cleanup") as root:
            outputs = root / "outputs"
            selected = outputs / "ro1"
            other = outputs / "ro2"
            (selected / "artifacts" / "nested").mkdir(parents=True)
            other.mkdir(parents=True)
            (selected / ".gitkeep").write_text("", encoding="utf-8")
            (selected / "result.json").write_text("stale", encoding="utf-8")
            (selected / "artifacts" / "nested" / "tool.txt").write_text("stale", encoding="utf-8")
            (other / "result.json").write_text("keep", encoding="utf-8")

            target, removed = clear_ro_output("RO1", outputs_root=outputs)

            self.assertEqual(target, selected.resolve())
            self.assertEqual(removed, 2)
            self.assertEqual([entry.name for entry in selected.iterdir()], [".gitkeep"])
            self.assertEqual((other / "result.json").read_text(encoding="utf-8"), "keep")

    def test_cleanup_keeps_gitkeep_and_gitignore_at_every_depth(self) -> None:
        """Layout files describe how outputs are versioned; a run must not delete them."""
        with workspace("selected_ro_cleanup_keeps_layout") as root:
            outputs = root / "outputs"
            artifacts = outputs / "ro1" / "artifacts"
            for name in ("generated", "boundary", "external_tools/case"):
                (artifacts / name).mkdir(parents=True)
            (artifacts / ".gitignore").write_text("generated/*\n", encoding="utf-8")
            (artifacts / "generated" / ".gitkeep").write_text("", encoding="utf-8")
            (artifacts / "generated" / "s01-c001.ttl").write_text("stale", encoding="utf-8")
            (artifacts / "boundary" / "old.ttl").write_text("stale", encoding="utf-8")
            (artifacts / "external_tools" / "case" / "merged.owl").write_text("stale", encoding="utf-8")
            (outputs / "ro1" / "builder_workflow.json").write_text("stale", encoding="utf-8")

            _, removed = clear_ro_output("RO1", outputs_root=outputs)

            self.assertEqual(removed, 4)
            self.assertTrue((artifacts / ".gitignore").is_file())
            self.assertTrue((artifacts / "generated" / ".gitkeep").is_file())
            self.assertFalse((artifacts / "generated" / "s01-c001.ttl").exists())
            self.assertFalse((artifacts / "boundary").exists(), "an emptied directory is removed")
            self.assertFalse((outputs / "ro1" / "builder_workflow.json").exists())

    def test_rejects_non_ro_selector_before_touching_outputs(self) -> None:
        with workspace("selected_ro_cleanup_rejects_escape") as root:
            outputs = root / "outputs"
            marker = outputs / "ro1" / "result.json"
            marker.parent.mkdir(parents=True)
            marker.write_text("keep", encoding="utf-8")

            with self.assertRaises(ValueError):
                clear_ro_output("../ro1", outputs_root=outputs)

            self.assertEqual(marker.read_text(encoding="utf-8"), "keep")

    def test_selective_clear_only_touches_the_given_scripts_outputs(self) -> None:
        """Resuming at ro1_external_tool_checks.py must not disturb the
        earlier steps' already-good output, including their .sha256 sidecars."""
        with workspace("selected_ro_cleanup_only") as root:
            outputs = root / "outputs"
            ro1 = outputs / "ro1"
            (ro1 / "artifacts" / "generated").mkdir(parents=True)
            (ro1 / "artifacts" / "external_tools" / "case").mkdir(parents=True)
            (ro1 / "case_manifest.json").write_text("keep", encoding="utf-8")
            (ro1 / "builder_workflow.json").write_text("keep", encoding="utf-8")
            (ro1 / "builder_workflow.json.sha256").write_text("keep", encoding="utf-8")
            (ro1 / "selection_fidelity.json").write_text("keep", encoding="utf-8")
            (ro1 / "artifacts" / "generated" / "s01-c001.ttl").write_text("keep", encoding="utf-8")
            (ro1 / "external_tools.json").write_text("stale", encoding="utf-8")
            (ro1 / "external_tools.json.sha256").write_text("stale", encoding="utf-8")
            (ro1 / "mutation_coverage.csv").write_text("stale", encoding="utf-8")
            (ro1 / "artifacts" / "external_tools" / "case" / "merged.owl").write_text(
                "stale", encoding="utf-8"
            )

            only_paths = set(SCRIPT_OUTPUTS["ro1_external_tool_checks.py"])
            target, removed = clear_ro_output("ro1", outputs_root=outputs, only=only_paths)

            self.assertEqual(target, ro1.resolve())
            self.assertEqual(removed, 4)
            self.assertTrue((ro1 / "case_manifest.json").is_file())
            self.assertTrue((ro1 / "builder_workflow.json").is_file())
            self.assertTrue((ro1 / "builder_workflow.json.sha256").is_file())
            self.assertTrue((ro1 / "selection_fidelity.json").is_file())
            self.assertTrue((ro1 / "artifacts" / "generated" / "s01-c001.ttl").is_file())
            self.assertFalse((ro1 / "external_tools.json").exists())
            self.assertFalse((ro1 / "external_tools.json.sha256").exists())
            self.assertFalse((ro1 / "mutation_coverage.csv").exists())
            self.assertFalse((ro1 / "artifacts" / "external_tools").exists())

    def test_script_outputs_union_matches_a_full_wipe(self) -> None:
        """Drift guard: if a script starts writing somewhere SCRIPT_OUTPUTS
        doesn't know about, a selective clear of every RO1 script together
        must still remove exactly what a full wipe would."""
        ro1_names = [name for name in SCRIPT_OUTPUTS if name.startswith("ro1_")]

        def build(outputs: Path) -> None:
            ro1 = outputs / "ro1"
            (ro1 / ".gitkeep").parent.mkdir(parents=True, exist_ok=True)
            (ro1 / ".gitkeep").write_text("", encoding="utf-8")
            for name in ro1_names:
                for relative in SCRIPT_OUTPUTS[name]:
                    path = ro1 / relative
                    if relative.startswith("artifacts/"):
                        path.mkdir(parents=True, exist_ok=True)
                        (path / "stub.txt").write_text("x", encoding="utf-8")
                    else:
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_text("x", encoding="utf-8")
                        if path.suffix in {".json", ".csv"}:
                            path.with_name(f"{path.name}.sha256").write_text(
                                "x", encoding="utf-8"
                            )

        with workspace("selected_ro_cleanup_full") as full_root, \
             workspace("selected_ro_cleanup_selective") as selective_root:
            build(full_root / "outputs")
            build(selective_root / "outputs")

            _, removed_full = clear_ro_output("ro1", outputs_root=full_root / "outputs")
            only_paths = {path for name in ro1_names for path in SCRIPT_OUTPUTS[name]}
            _, removed_selective = clear_ro_output(
                "ro1", outputs_root=selective_root / "outputs", only=only_paths
            )

            self.assertEqual(removed_full, removed_selective)
            full_survivors = sorted(
                p.relative_to(full_root / "outputs" / "ro1")
                for p in (full_root / "outputs" / "ro1").rglob("*")
            )
            selective_survivors = sorted(
                p.relative_to(selective_root / "outputs" / "ro1")
                for p in (selective_root / "outputs" / "ro1").rglob("*")
            )
            self.assertEqual(full_survivors, selective_survivors)
            self.assertEqual(full_survivors, [Path(".gitkeep")])


class MissingPrerequisitesTests(unittest.TestCase):
    def test_detects_an_absent_upstream_file(self) -> None:
        with workspace("missing_prereq_absent") as root:
            missing = missing_prerequisites(
                ["ro1_conformance_reasoning.py"], ro="ro1", outputs_root=root / "outputs"
            )
            self.assertEqual(
                missing, ["artifacts/generated", "case_manifest.json", "external_tools.json"]
            )

    def test_satisfied_once_the_upstream_files_exist(self) -> None:
        with workspace("missing_prereq_present") as root:
            ro1 = root / "outputs" / "ro1"
            ro1.mkdir(parents=True)
            (ro1 / "case_manifest.json").write_text("x", encoding="utf-8")
            (ro1 / "artifacts" / "generated").mkdir(parents=True)
            (ro1 / "external_tools.json").write_text("x", encoding="utf-8")

            missing = missing_prerequisites(
                ["ro1_conformance_reasoning.py"], ro="ro1", outputs_root=root / "outputs"
            )
            self.assertEqual(missing, [])

    def test_satisfied_by_a_co_resumed_producer_not_yet_on_disk(self) -> None:
        """Resuming at external_tool_checks *and* conformance_reasoning together
        is fine even though external_tools.json does not exist yet -- the first
        of the two will produce it before the second needs it."""
        with workspace("missing_prereq_co_resumed") as root:
            ro1 = root / "outputs" / "ro1"
            ro1.mkdir(parents=True)
            (ro1 / "case_manifest.json").write_text("x", encoding="utf-8")
            (ro1 / "artifacts" / "generated").mkdir(parents=True)

            missing = missing_prerequisites(
                ["ro1_external_tool_checks.py", "ro1_conformance_reasoning.py"],
                ro="ro1",
                outputs_root=root / "outputs",
            )
            self.assertEqual(missing, [])


class ValidationGraphCleanupTests(unittest.TestCase):
    class _FakeClient:
        def __init__(self, graphs):
            self._graphs = list(graphs)
            self.dropped: list[str] = []

        def named_graphs(self):
            return list(self._graphs)

        def drop_graph(self, named_graph):
            self.dropped.append(named_graph)
            self._graphs = [
                item for item in self._graphs if item["named_graph"] != named_graph
            ]

    def test_only_evaluation_created_graphs_are_listed(self) -> None:
        client = self._FakeClient(
            [
                {"named_graph": "urn:arrowmapper:validation:ro1:seed:1", "type": "custom"},
                {"named_graph": "http://rds.posccaesar.org/PLM_Core", "type": "core"},
                {"named_graph": "urn:arrowmapper:validation:ro2:template:1:batch:001", "type": "custom"},
            ]
        )
        self.assertEqual(
            custom_graphs(client),
            [
                "urn:arrowmapper:validation:ro1:seed:1",
                "urn:arrowmapper:validation:ro2:template:1:batch:001",
            ],
        )

    def test_clearing_drops_every_custom_graph_and_leaves_core_alone(self) -> None:
        client = self._FakeClient(
            [
                {"named_graph": "urn:arrowmapper:validation:ro1:seed:1", "type": "custom"},
                {"named_graph": "http://rds.posccaesar.org/PLM_Core", "type": "core"},
            ]
        )
        dropped = clear_custom_graphs(client)
        self.assertEqual(dropped, ["urn:arrowmapper:validation:ro1:seed:1"])
        self.assertEqual(custom_graphs(client), [])
        self.assertNotIn("http://rds.posccaesar.org/PLM_Core", client.dropped)

    def test_clearing_an_already_clean_store_is_a_no_op(self) -> None:
        client = self._FakeClient(
            [{"named_graph": "http://rds.posccaesar.org/PLM_Core", "type": "core"}]
        )
        self.assertEqual(clear_custom_graphs(client), [])
        self.assertEqual(client.dropped, [])


class TestDatabaseGuardTests(unittest.TestCase):
    def test_accepts_explicit_evaluation_database(self) -> None:
        target = require_test_database(
            {
                "ARROWMAPPER_VALIDATION_MODE": "1",
                "ARROWMAPPER_VALIDATION_DATABASE_URL": (
                    "postgresql://arrow_mapper_test:secret@localhost:55432/arrow_mapper_validation_test"
                ),
                "DATABASE_URL": "postgresql://user:secret@localhost/arrow_mapper_db",
            }
        )
        self.assertEqual(target.database, "arrow_mapper_validation_test")
        self.assertEqual(target.port, 55432)

    def test_rejects_normal_application_database(self) -> None:
        with self.assertRaises(UnsafeEvaluationDatabase):
            validate_test_database_url("postgresql://user:secret@localhost/arrow_mapper_db")

    def test_requires_explicit_evaluation_mode(self) -> None:
        with self.assertRaises(UnsafeEvaluationDatabase):
            require_test_database(
                {"ARROWMAPPER_VALIDATION_DATABASE_URL": "postgresql://user:secret@localhost/example_test"}
            )


class ValidationFixtureTests(unittest.TestCase):
    def test_fixture_catalogue_has_five_tenants_and_both_roles(self) -> None:
        config = load_fixture_config()
        self.assertEqual(len(config["companies"]), 5)
        emails = []
        for company in config["companies"]:
            self.assertEqual({account["role"] for account in company["accounts"]}, {"user", "admin"})
            emails.extend(account["email"].lower() for account in company["accounts"])
        self.assertEqual(len(emails), 10)
        self.assertEqual(len(emails), len(set(emails)))

    def test_fixture_catalogue_keeps_legacy_company_a_and_b_users(self) -> None:
        config = load_fixture_config()
        users = {
            account["email"]: account["password"]
            for company in config["companies"]
            for account in company["accounts"]
            if account["role"] == "user"
        }
        self.assertEqual(users["a@a.com"], "a")
        self.assertEqual(users["b@b.com"], "b")

    def test_validation_api_guard_accepts_only_expected_loopback_port(self) -> None:
        environment = {"ARROWMAPPER_VALIDATION_BACKEND_PORT": "8100"}
        self.assertEqual(
            validate_validation_api_url("http://localhost:8100", environment),
            "http://localhost:8100",
        )
        with self.assertRaises(ValidationSeedError):
            validate_validation_api_url("http://localhost:8000", environment)
        with self.assertRaises(ValidationSeedError):
            validate_validation_api_url("http://example.com:8100", environment)
        with self.assertRaises(ValidationSeedError):
            validate_validation_api_url(
                "http://localhost:8000", {"ARROWMAPPER_VALIDATION_BACKEND_PORT": "8000"}
            )


class TraceabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.claims = load_config(PACKAGE_ROOT / "config" / "claims.yaml")
        cls.preregistration = load_config(PACKAGE_ROOT / "config" / "preregistration.yaml")
        cls.seeds = load_config(PACKAGE_ROOT / "config" / "seeds.yaml")
        cls.environment = load_config(PACKAGE_ROOT / "config" / "environment.yaml")

    def test_registered_configuration_is_internally_consistent(self) -> None:
        self.assertEqual(
            validate_configs(self.claims, self.preregistration, self.seeds, self.environment), []
        )

    def test_evidence_study_id_must_match_registered_owner(self) -> None:
        with workspace("evidence-study-id") as root:
            path = root / "ro2" / "selection_correctness.json"
            path.parent.mkdir(parents=True)
            path.write_text(
                json.dumps({"study_id": "E-RO2-UNIT-ENTAILMENT", "verdict": "supported"}),
                encoding="utf-8",
            )
            errors = validate_evidence_study_ids(self.claims, self.preregistration, root)
        self.assertTrue(any("unknown study_id" in error for error in errors), errors)

    def test_registered_evidence_study_id_is_accepted(self) -> None:
        with workspace("evidence-study-id-valid") as root:
            path = root / "ro2" / "selection_correctness.json"
            path.parent.mkdir(parents=True)
            path.write_text(
                json.dumps({"study_id": "E-RO2", "verdict": "supported"}),
                encoding="utf-8",
            )
            errors = validate_evidence_study_ids(self.claims, self.preregistration, root)
        self.assertEqual(errors, [])

    def test_evidence_cannot_claim_a_different_registered_study(self) -> None:
        with workspace("evidence-study-id-wrong-owner") as root:
            path = root / "ro2" / "selection_correctness.json"
            path.parent.mkdir(parents=True)
            path.write_text(
                json.dumps({"study_id": "E-RO1", "verdict": "supported"}),
                encoding="utf-8",
            )
            errors = validate_evidence_study_ids(self.claims, self.preregistration, root)
        self.assertTrue(any("expected one of ['E-RO2']" in error for error in errors), errors)

    def test_baseline_report_is_mapped_but_unresolved(self) -> None:
        claims = copy.deepcopy(self.claims)
        for claim in claims["claims"]:
            if claim["verdict"] != "out_of_scope":
                claim["verdict"] = "pending"
        with workspace("traceability") as root:
            report = build_report(claims, root)
        metrics = report["metrics"]
        self.assertEqual(metrics["rq_clause_count"], 8)
        self.assertEqual(metrics["claim_count"], 17)
        self.assertEqual(metrics["evaluation_coverage"], 1.0)
        self.assertEqual(metrics["independent_oracle_coverage"], 1.0)
        self.assertEqual(metrics["unresolved_claims"], metrics["claim_count"])
        self.assertEqual(metrics["claims_with_complete_evidence"], 0)

    def test_strict_scope_respects_shared_claim_verdict_ownership(self) -> None:
        with workspace("traceability-shared-owner") as root:
            ro3 = build_report(self.claims, root, ["RO3"])
            ro4 = build_report(self.claims, root, ["RO4"])
        self.assertNotIn("C-RQ-SAVE-GATE", ro3["strict_scope"]["scoped_claim_ids"])
        self.assertIn("C-RQ-SAVE-GATE", ro4["strict_scope"]["scoped_claim_ids"])


if __name__ == "__main__":
    unittest.main()
