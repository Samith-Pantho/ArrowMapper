from __future__ import annotations

import json
import shutil
import subprocess
import sys
import unittest
from contextlib import contextmanager
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
EVALUATION_ROOT = PACKAGE_ROOT.parent
REPO_ROOT = EVALUATION_ROOT.parent
TEST_WORK_ROOT = PACKAGE_ROOT / "tests" / "_work"
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.claim_traceability import build_report, load_config, validate_configs
from validation.clear_ro_outputs import clear_ro_output
from validation.common.evidence import (
    dirty_pathspec,
    git_revision,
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
        self.assertTrue(all(len(seeds) == 15 for seeds in book.groups.values()))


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
                repo_root=REPO_ROOT,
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

    def test_baseline_report_is_mapped_but_unresolved(self) -> None:
        with workspace("traceability") as root:
            report = build_report(self.claims, root)
        metrics = report["metrics"]
        self.assertEqual(metrics["rq_clause_count"], 8)
        self.assertEqual(metrics["claim_count"], 17)
        self.assertEqual(metrics["evaluation_coverage"], 1.0)
        self.assertEqual(metrics["independent_oracle_coverage"], 1.0)
        self.assertEqual(metrics["unresolved_claims"], metrics["claim_count"])
        self.assertEqual(metrics["claims_with_complete_evidence"], 0)


if __name__ == "__main__":
    unittest.main()


class DirtyTreeTests(unittest.TestCase):
    """The dirty check must judge source and configuration, not generated evidence."""

    @staticmethod
    def _git(root: Path, *args: str) -> None:
        subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.test", *args],
            cwd=root, check=True, capture_output=True,
        )

    def _repo(self, root: Path) -> Path:
        (root / "Evaluation" / "validation" / "outputs" / "ro1").mkdir(parents=True)
        (root / "Evaluation" / "validation" / "ro1_x.py").write_text("x = 1\n", encoding="utf-8")
        (root / "Evaluation" / "validation" / "outputs" / "ro1" / "old.json").write_text("{}", encoding="utf-8")
        self._git(root, "init", "-q")
        self._git(root, "add", "-A")
        self._git(root, "commit", "-q", "-m", "base")
        return root

    def test_evidence_changes_alone_do_not_make_the_tree_dirty(self) -> None:
        with workspace("dirty_outputs_only") as root:
            repo = self._repo(root)
            outputs = repo / "Evaluation" / "validation" / "outputs" / "ro1"
            (outputs / "old.json").unlink()                                 # cleared by the run
            (outputs / "builder_workflow.json").write_text("{}", "utf-8")   # written by the run
            (outputs / "artifacts").mkdir()
            (outputs / "artifacts" / "s01.ttl").write_text("x", "utf-8")

            self.assertFalse(git_revision(repo)["dirty"])

    def test_a_source_change_still_makes_the_tree_dirty(self) -> None:
        with workspace("dirty_source_change") as root:
            repo = self._repo(root)
            (repo / "Evaluation" / "validation" / "ro1_x.py").write_text("x = 2\n", "utf-8")

            self.assertTrue(git_revision(repo)["dirty"])

    def test_a_new_untracked_source_file_makes_the_tree_dirty(self) -> None:
        with workspace("dirty_untracked_source") as root:
            repo = self._repo(root)
            (repo / "Evaluation" / "validation" / "ro1_new.py").write_text("y = 1\n", "utf-8")

            self.assertTrue(git_revision(repo)["dirty"])

    def test_shell_guard_pathspec_agrees_with_the_python_check(self) -> None:
        """run_validations.sh runs from Evaluation/ and must reach the same verdict."""
        with workspace("dirty_shell_agreement") as root:
            repo = self._repo(root)
            evaluation = repo / "Evaluation"
            shell = ["git", "-C", str(evaluation), "status", "--porcelain",
                     "--", ".", ":(exclude)validation/outputs"]

            (evaluation / "validation" / "outputs" / "ro1" / "new.json").write_text("{}", "utf-8")
            self.assertEqual(subprocess.check_output(shell, text=True).strip(), "")
            self.assertFalse(git_revision(repo)["dirty"])

            (evaluation / "validation" / "ro1_x.py").write_text("x = 3\n", "utf-8")
            self.assertNotEqual(subprocess.check_output(shell, text=True).strip(), "")
            self.assertTrue(git_revision(repo)["dirty"])

    def test_the_script_and_the_module_name_the_same_exclusion(self) -> None:
        script = (EVALUATION_ROOT / "run_validations.sh").read_text(encoding="utf-8")
        self.assertIn(":(exclude)validation/outputs", script)
        self.assertEqual(dirty_pathspec()[1], ":(exclude)Evaluation/validation/outputs")
