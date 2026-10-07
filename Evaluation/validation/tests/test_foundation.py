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
from validation.clear_ro_outputs import SCRIPT_OUTPUTS, clear_ro_output, missing_prerequisites, verify_steps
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


class StackSlotsTests(unittest.TestCase):
    """How many validation stacks run side by side comes from the machine, never from a constant."""

    def test_the_smallest_of_cores_memory_and_units_decides(self) -> None:
        from validation.parallel_slots import stack_slots

        self.assertEqual(stack_slots(4, cores=20, memory_gib=15.5), 4)      # 12.4 GiB / 3 GiB = 4
        self.assertEqual(stack_slots(4, cores=20, memory_gib=9.0), 2)       # memory limits
        self.assertEqual(stack_slots(4, cores=4, memory_gib=64.0), 1)       # cores limit: 3.2 / 2
        self.assertEqual(stack_slots(2, cores=64, memory_gib=64.0), 2)      # never more than the units
        self.assertEqual(stack_slots(4, cores=1, memory_gib=1.0), 1)        # at least one

    def test_a_larger_machine_gets_more_stacks_without_any_change(self) -> None:
        from validation.parallel_slots import stack_slots

        small = stack_slots(10, cores=8, memory_gib=16.0)
        large = stack_slots(10, cores=32, memory_gib=64.0)
        self.assertLess(small, large)

    def test_unknown_memory_leaves_the_cores_and_units_to_decide(self) -> None:
        from validation import parallel_slots

        with mock.patch.object(parallel_slots, "available_memory_gib", return_value=None):
            self.assertEqual(parallel_slots.stack_slots(4, cores=20), 4)

    def test_the_cores_are_read_from_the_machine(self) -> None:
        from validation import parallel_slots

        with mock.patch.object(parallel_slots.os, "sched_getaffinity", create=True, return_value=set(range(12))):
            self.assertEqual(parallel_slots.available_cores(), 12)
            self.assertEqual(parallel_slots.stack_slots(10, memory_gib=1000.0), 4)   # 12 * 0.8 / 2


class VerifyStepsTests(unittest.TestCase):
    """A run continued from a later step reuses the earlier steps' evidence only if it is usable."""

    def write(self, directory: Path, name: str, verdict: str | None, *, sidecar: bool = True) -> None:
        import hashlib

        payload = json.dumps({"verdict": verdict} if verdict else {"cases": []}).encode("utf-8")
        (directory / name).write_bytes(payload)
        if sidecar:
            (directory / f"{name}.sha256").write_text(f"{hashlib.sha256(payload).hexdigest()}  {name}\n", encoding="utf-8")

    def test_supported_evidence_with_a_matching_checksum_can_be_reused(self) -> None:
        with workspace("verify_steps_ok") as root:
            directory = root / "outputs" / "ro2"
            (directory / "artifacts").mkdir(parents=True)
            self.write(directory, "selection_correctness.json", "supported")
            self.assertEqual(verify_steps(["ro2_selection_correctness.py"], ro="ro2", outputs_root=root / "outputs"), [])

    def test_missing_pending_not_supported_and_altered_evidence_are_reported(self) -> None:
        with workspace("verify_steps_bad") as root:
            outputs = root / "outputs"
            directory = outputs / "ro3"
            directory.mkdir(parents=True)
            names = ["ro3_metamorphic_relations.py", "ro3_iri_differential.py", "ro3_layer_ablation.py"]
            self.write(directory, "metamorphic.json", "not_supported")
            self.write(directory, "iri_differential.json", "supported")
            (directory / "iri_differential.json").write_text('{"verdict": "supported", "edited": true}', encoding="utf-8")
            problems = verify_steps(names, ro="ro3", outputs_root=outputs)
            self.assertIn("ro3_metamorphic_relations.py: metamorphic.json reports not_supported", problems)
            self.assertIn("ro3_iri_differential.py: iri_differential.json does not match its checksum", problems)
            self.assertIn("ro3_layer_ablation.py: layer_ablation.json is missing", problems)

    def test_partially_supported_evidence_can_be_reused(self) -> None:
        with workspace("verify_steps_partial") as root:
            directory = root / "outputs" / "ro2"
            directory.mkdir(parents=True)
            self.write(directory, "selection_correctness.json", "partially_supported")
            self.assertEqual(verify_steps(["ro2_selection_correctness.py"], ro="ro2", outputs_root=root / "outputs"), [])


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


class StudyLogFormatTests(unittest.TestCase):
    """Every study logs ``time | RO | study | details``, whatever objective it belongs to."""

    LINE = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+0[23]:00 \| (RO[1-5]|SUPPORTING) \| [a-z0-9_]+ \| .+$"

    def test_the_ro_column_comes_from_the_study_name(self) -> None:
        from validation.common.run_log import ro_label

        self.assertEqual(
            [ro_label(name) for name in ("ro1_builder_workflow", "ro2_klm_model", "ro3_layer_ablation",
                                         "ro4_state_machine", "ro5_export_privacy", "supporting_tenant_isolation")],
            ["RO1", "RO2", "RO3", "RO4", "RO5", "SUPPORTING"],
        )
        self.assertEqual(ro_label("something_else"), "-")

    def test_every_line_has_four_columns_and_prints_are_captured_in_the_same_format(self) -> None:
        import io
        import re
        import tempfile

        from validation.common.run_log import event, run_logged

        for study in ("ro1_builder_workflow", "ro3_layer_ablation", "supporting_tenant_isolation"):
            with tempfile.TemporaryDirectory() as folder:
                console = io.StringIO()

                def body() -> int:
                    print("a plain print from the study")
                    print("progress 5/10", end="\r")
                    print("progress 10/10")
                    event("an event", count=3)
                    return 0

                run_logged(study, body, root=Path(folder), stream=console, heartbeat_seconds=60.0)
                lines = console.getvalue().splitlines()
                self.assertTrue(all(re.match(self.LINE, line) for line in lines), lines)
                text = (Path(folder) / f"{study}.log").read_text(encoding="utf-8")
                self.assertEqual(text.splitlines(), lines)
                label = lines[0].split(" | ")[1]
                self.assertTrue(all(line.split(" | ")[1:3] == [label, study] for line in lines))
                details = [line.split(" | ", 3)[3] for line in lines]
                for expected in ("a plain print from the study", "progress 5/10", "progress 10/10", "an event | count=3"):
                    self.assertIn(expected, details)

    def test_stdout_and_stderr_are_restored_after_the_study(self) -> None:
        import io
        import tempfile

        from validation.common.run_log import run_logged

        before = (sys.stdout, sys.stderr)
        with tempfile.TemporaryDirectory() as folder:
            run_logged("ro2_klm_model", lambda: 0, root=Path(folder), stream=io.StringIO(), heartbeat_seconds=60.0)
        self.assertEqual((sys.stdout, sys.stderr), before)

    def test_every_ro1_to_ro3_study_script_runs_inside_the_log(self) -> None:
        for path in sorted(PACKAGE_ROOT.glob("ro[123]_*.py")):
            text = path.read_text(encoding="utf-8")
            self.assertIn(f'run_logged("{path.stem}", main)', text, path.name)

    def test_a_long_loop_logs_at_every_hundred_items_and_at_the_end(self) -> None:
        import io
        import tempfile

        from validation.common.run_log import Progress, run_logged

        with tempfile.TemporaryDirectory() as folder:
            console = io.StringIO()

            def body() -> int:
                progress = Progress("cases", 250, seconds=3600.0)
                for _ in range(250):
                    progress.step()
                return 0

            run_logged("ro1_unit_loop", body, root=Path(folder), stream=console, heartbeat_seconds=60.0)
        lines = [line.split(" | ", 3)[3] for line in console.getvalue().splitlines() if " | cases: " in line]
        self.assertEqual([line.split(" | ")[0] for line in lines], ["cases: 100/250 (40%)", "cases: 200/250 (80%)", "cases: 250/250 (100%)"])

    def test_a_slow_loop_with_few_items_still_logs_when_time_passes(self) -> None:
        import io
        import tempfile

        from validation.common.run_log import Progress, run_logged

        clock = iter(range(0, 1000, 70))
        with tempfile.TemporaryDirectory() as folder:
            console = io.StringIO()

            def body() -> int:
                progress = Progress("slow cases", 5, seconds=60.0, clock=lambda: float(next(clock)))
                for _ in range(5):
                    progress.step()
                return 0

            run_logged("ro1_unit_slow", body, root=Path(folder), stream=console, heartbeat_seconds=60.0)
        self.assertEqual(sum(" | slow cases: " in line for line in console.getvalue().splitlines()), 5)

    def test_track_wraps_a_loop_and_keeps_the_items(self) -> None:
        import io
        import tempfile

        from validation.common.run_log import run_logged, track

        seen = []

        def body() -> int:
            seen.extend(track(list(range(205)), "items", seconds=3600.0))
            return 0

        with tempfile.TemporaryDirectory() as folder:
            console = io.StringIO()
            run_logged("ro2_unit_track", body, root=Path(folder), stream=console, heartbeat_seconds=60.0)
        self.assertEqual(seen, list(range(205)))
        self.assertEqual(sum(" | items: " in line for line in console.getvalue().splitlines()), 3)

    def test_every_study_that_handles_a_hundred_items_reports_its_progress(self) -> None:
        """Each long RO1 to RO5 study logs through ``track``, ``Progress`` or its own count-based interval."""
        long_running = {
            "ro1_all_class_roundtrip": "track(", "ro1_builder_workflow": "track(", "ro1_competency_questions": "track(",
            "ro1_conformance_reasoning": "track(", "ro1_template_oracle": "track(",
            "ro2_selection_correctness": "should_report_progress", "ro2_unit_entailment": "track(",
            "ro2_walkthrough_repeated": "should_report_progress",
            "ro3_validation_effectiveness": "interval: int = 100", "ro3_metamorphic_relations": "track(",
            "ro3_iri_differential": "Progress(", "ro3_shacl_differential": "should_report_progress",
            "ro4_state_machine": "% 100 == 0", "ro4_invariants": "track(",
            "ro5_comparison_metamorphic": "Progress(", "ro5_export_contract": "Progress(", "ro5_export_privacy": "Progress(",
        }
        for name, marker in long_running.items():
            text = (PACKAGE_ROOT / f"{name}.py").read_text(encoding="utf-8")
            self.assertIn(marker, text, name)

    def test_the_log_directory_follows_the_study_name(self) -> None:
        from validation.common.ro4_log import LOG_BASE, StudyLog

        for study, folder in (("ro1_semantics", "ro1"), ("ro3_layer_ablation", "ro3"), ("ro5_export_contract", "ro5"),
                              ("supporting_tenant_isolation", "supporting")):
            self.assertEqual(StudyLog(study).root, LOG_BASE / folder)


class RegisteredInputTests(unittest.TestCase):
    """Every study lists the files its scripts read; the ones that never change carry a SHA-256 that still matches."""

    PREREGISTRATION = PACKAGE_ROOT / "config" / "preregistration.yaml"

    def test_only_files_that_never_change_carry_a_hash_and_each_still_matches(self) -> None:
        from validation.common.evidence import verify_registered_inputs

        result = verify_registered_inputs(self.PREREGISTRATION, PACKAGE_ROOT.parent.parent)
        self.assertEqual([item for item in result["inputs"] if not item["matches"]], [])
        self.assertTrue(result["valid"])
        for item in result["inputs"]:
            name = Path(item["path"]).name
            self.assertTrue(
                item["path"].startswith("IDO-PCA RDL/") or name in {"manifest.sha256", "tools.yaml"}, item["path"]
            )
        for item in result["unhashed"]:
            self.assertNotIn(item["path"].split("/")[0], {"IDO-PCA RDL"}, item)

    def test_every_study_registers_the_files_its_scripts_read(self) -> None:
        registration = json.loads(self.PREREGISTRATION.read_text(encoding="utf-8"))
        paths = {study["id"]: {Path(item["path"]).name for item in study["inputs"]} for study in registration["studies"]}
        self.assertIn("seeds.yaml", paths["E-RO1"] & paths["E-RO2"] & paths["E-RO3"] & paths["E-RO4"] & paths["E-RO5"]
                      & paths["E-SUPPORTING"])
        self.assertLessEqual({"tools.yaml", "mutation_operators.yaml", "robot_report_classification.yaml",
                              "robot_report_profile.txt", "ro1_decisions.yaml", "ro1_oops_dispositions.yaml"}, paths["E-RO1"])
        self.assertLessEqual({"ro2_cost_model.yaml", "manifest.sha256"}, paths["E-RO2"])
        self.assertLessEqual({"ro3_fault_catalogue.yaml", "ro3_frozen_decisions.yaml", "tools.yaml"}, paths["E-RO3"])
        self.assertLessEqual({"ro4_invariants.yaml", "ro4_decision_table.yaml", "ro4_operations.yaml"}, paths["E-RO4"])
        self.assertLessEqual({"ro5_relations.yaml", "ro5_export_contract.yaml", "test_fixtures.yaml"}, paths["E-RO5"])
        self.assertLessEqual({"supporting_cases.yaml", "docker-compose.validation.yml"}, paths["E-SUPPORTING"])

    def test_a_changed_or_missing_registered_file_is_reported_for_its_study_only(self) -> None:
        import tempfile

        from validation.common.evidence import sha256_file, verify_registered_inputs

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "one.txt").write_text("one", encoding="utf-8")
            (root / "two.txt").write_text("two", encoding="utf-8")
            registration = {"studies": [
                {"id": "E-A", "inputs": [{"path": "one.txt", "sha256": sha256_file(root / "one.txt")}]},
                {"id": "E-B", "inputs": [{"path": "two.txt", "sha256": sha256_file(root / "two.txt")},
                                         {"path": "missing.txt", "sha256": "0" * 64},
                                         {"path": "free.txt"}]},
            ]}
            path = root / "prereg.json"
            path.write_text(json.dumps(registration), encoding="utf-8")
            self.assertTrue(verify_registered_inputs(path, root, ["E-A"])["valid"])
            both = verify_registered_inputs(path, root)
            self.assertFalse(both["valid"])
            self.assertEqual([item["path"] for item in both["inputs"] if not item["matches"]], ["missing.txt"])
            self.assertEqual(both["unhashed"], [{"study": "E-B", "path": "free.txt"}])
            (root / "one.txt").write_text("edited", encoding="utf-8")
            self.assertFalse(verify_registered_inputs(path, root, ["E-A"])["valid"])
            self.assertTrue(verify_registered_inputs(path, root, ["E-B"])["inputs"][0]["matches"])
            self.assertFalse(verify_registered_inputs(path, root, ["E-Z"])["valid"])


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
