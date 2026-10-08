"""The pure parts of sharded execution: sizing the pool, dividing the seeds, the shard files, the JVM flags."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE_ROOT.parent))

from validation import parallel_slots, shard_runner
from validation.common import sharding
from validation.common.ro1_tools import DEFAULT_ROBOT_JVM_FLAGS, robot_jvm_flags
from validation.common.ro5_relations import Ledger


class PlanWorkersTests(unittest.TestCase):
    def test_memory_binds_on_a_host_with_little_docker_memory(self) -> None:
        plan = parallel_slots.plan_workers(10, "stack", cores=20, memory_gib=13.87)
        self.assertEqual(plan["workers"], 6)          # 13.87 * 0.9 / 2.0
        self.assertEqual(plan["binding"], "memory")

    def test_never_more_workers_than_units(self) -> None:
        plan = parallel_slots.plan_workers(3, "stack", cores=64, memory_gib=256.0)
        self.assertEqual((plan["workers"], plan["binding"]), (3, "units"))

    def test_cores_bind_a_stack_free_pool(self) -> None:
        plan = parallel_slots.plan_workers(20, "process", cores=20, memory_gib=64.0)
        self.assertEqual((plan["workers"], plan["binding"]), (6, "cores"))   # 20 * 0.9 / 3.0

    def test_memory_does_not_bind_a_process_pool_on_a_normal_reading(self) -> None:
        # the figure that once gave two processes: 4.91 GiB free right after the stacks were removed
        plan = parallel_slots.plan_workers(20, "process", cores=20, memory_gib=4.91)
        self.assertEqual((plan["workers"], plan["binding"]), (5, "memory"))
        self.assertEqual(shard_runner.process_groups(range(20), -(-20 // -(-20 // plan["workers"])))[0], [0, 5, 10, 15])

    def test_cores_held_by_running_stacks_are_not_offered_twice(self) -> None:
        free = parallel_slots.plan_workers(20, "process", cores=20, memory_gib=64.0)
        beside = parallel_slots.plan_workers(20, "process", cores=20, memory_gib=64.0, reserved_cores=6.0)
        self.assertEqual((free["workers"], beside["workers"]), (6, 4))     # (18 - 6) / 3
        self.assertEqual(parallel_slots.plan_workers(20, "process", cores=20, memory_gib=64.0, reserved_cores=40.0)["workers"], 1)

    def test_the_best_of_several_host_readings_is_used(self) -> None:
        readings = iter([4.9, 7.0, 6.2, None])
        pauses = []
        best = parallel_slots.settled_host_memory_gib(4, 2.0, sleep=pauses.append, read=lambda: next(readings))
        self.assertEqual((best, pauses), (7.0, [2.0, 2.0, 2.0]))
        self.assertIsNone(parallel_slots.settled_host_memory_gib(2, 0.0, sleep=lambda _: None, read=lambda: None))

    def test_always_at_least_one_and_a_cap_is_honoured(self) -> None:
        self.assertEqual(parallel_slots.plan_workers(10, "stack", cores=1, memory_gib=0.5)["workers"], 1)
        self.assertEqual(parallel_slots.plan_workers(10, "stack", cores=64, memory_gib=256.0, max_workers=4)["workers"], 4)

    def test_the_environment_changes_the_reservation_and_the_share(self) -> None:
        with mock.patch.dict("os.environ", {"ARROWMAPPER_STACK_MEMORY_GIB": "1.0", "ARROWMAPPER_PARALLEL_SHARE": "0.5"}):
            plan = parallel_slots.plan_workers(10, "stack", cores=64, memory_gib=10.0)
        self.assertEqual(plan["workers"], 5)           # 10 * 0.5 / 1.0

    def test_the_legacy_function_keeps_its_figures(self) -> None:
        self.assertEqual(parallel_slots.stack_slots(4, cores=20, memory_gib=9.0), 2)


class PartitionTests(unittest.TestCase):
    def test_every_seed_lands_on_exactly_one_worker(self) -> None:
        groups = shard_runner.partition(range(10), 4)
        self.assertEqual(sorted(index for group in groups for index in group), list(range(10)))
        self.assertTrue(all(group == sorted(group) for group in groups))

    def test_a_heavy_seed_gets_a_worker_to_itself(self) -> None:
        groups = shard_runner.partition(range(10), 4, {0: 3.3})
        self.assertIn([0], groups)

    def test_a_pool_is_not_larger_than_it_needs_to_be(self) -> None:
        # ten seeds take two rounds on five workers and on six alike
        self.assertEqual(len(shard_runner.fewest_workers(range(10), 6)), 5)
        self.assertEqual(len(shard_runner.fewest_workers(range(10), 3)), 3)
        # a heavy first seed lets the rest share fewer workers
        groups = shard_runner.fewest_workers(range(10), 6, {0: 3.3})
        self.assertLessEqual(shard_runner.makespan(groups, {0: 3.3}), 3.3)
        self.assertLess(len(groups), 6)

    def test_sampled_cases_are_dealt_round_robin(self) -> None:
        self.assertEqual(shard_runner.process_groups(range(6), 3), [[0, 3], [1, 4], [2, 5]])

    def test_every_objective_has_a_pipeline_of_known_studies(self) -> None:
        for objective, stages in shard_runner.PIPELINES.items():
            for stage in stages:
                names = [item.study for item in stage.studies] if isinstance(stage, shard_runner.Shards) else [stage.study]
                for name in names:
                    self.assertTrue((PACKAGE_ROOT / name).is_file(), f"{objective}: {name}")
                    self.assertTrue(name.startswith(objective + "_"), f"{objective}: {name}")


class ShardFileTests(unittest.TestCase):
    def test_selection_keeps_the_position_in_the_full_list(self) -> None:
        self.assertEqual(sharding.select([11, 22, 33, 44], "1,3"), [(2, 22), (4, 44)])
        self.assertEqual(sharding.select([11, 22], None), [(1, 11), (2, 22)])
        with self.assertRaises(ValueError):
            sharding.parse_indexes("0,0", 5)
        with self.assertRaises(ValueError):
            sharding.parse_indexes("7", 5)

    def test_shards_round_trip_and_come_back_in_seed_order(self) -> None:
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict("os.environ", {sharding.SHARD_ID_ENVIRONMENT: "1"}):
            sharding.write_shard(folder, "study", {"rows": [3]}, seeds=[30])
            with mock.patch.dict("os.environ", {sharding.SHARD_ID_ENVIRONMENT: "0"}):
                sharding.write_shard(folder, "study", {"rows": [1]}, seeds=[10])
            shards = sharding.read_shards(folder, "study")
            self.assertEqual([shard["data"]["rows"] for shard in shards], [[1], [3]])
            self.assertEqual(sharding.merged_seeds(shards), [10, 30])
            with self.assertRaises(FileNotFoundError):
                sharding.read_shards(folder, "other")

    def test_a_seed_run_twice_is_refused(self) -> None:
        with self.assertRaises(RuntimeError):
            sharding.merged_seeds([{"seeds": [1, 2]}, {"seeds": [2, 3]}])

    def test_records_are_put_back_in_registered_order(self) -> None:
        records = [{"seed": 30, "n": 1}, {"seed": 10, "n": 2}, {"seed": 30, "n": 3}, {"seed": 20, "n": 4}]
        ordered = sharding.order_by_seed(records, [10, 20, 30])
        self.assertEqual([item["n"] for item in ordered], [2, 4, 1, 3])      # stable inside a seed

    def test_completeness_is_about_the_registered_seeds(self) -> None:
        self.assertTrue(sharding.is_complete([3, 1, 2], [1, 2, 3]))
        self.assertFalse(sharding.is_complete([1, 2], [1, 2, 3]))


class LedgerRoundTripTests(unittest.TestCase):
    def test_a_ledger_survives_json(self) -> None:
        ledger = Ledger()
        ledger.check("MR1", "S1", "scenario-1", True)
        ledger.check("MR1", "S1", "scenario-2", False, "differs")
        ledger.check("MR6", "S2", "scenario-3", True)
        ledger.name_tie_variations = 2
        ledger.samples["follow_up_rename"] += 4
        copy = Ledger.from_dict(json.loads(json.dumps(ledger.to_dict())))
        self.assertEqual(copy.test_count("MR1"), 2)
        self.assertEqual(copy.violation_count("MR1", "S1"), 1)
        self.assertEqual(copy.violations, ledger.violations)
        self.assertEqual((copy.name_tie_variations, dict(copy.samples)), (2, {"follow_up_rename": 4}))

    def test_merging_per_seed_ledgers_keeps_the_violation_order(self) -> None:
        first, second, whole = Ledger(), Ledger(), Ledger()
        for ledger, scenario in ((first, "a"), (second, "b")):
            ledger.check("MR1", "S1", scenario, False)
            whole.check("MR1", "S1", scenario, False)
        merged = Ledger()
        merged.merge(first)
        merged.merge(second)
        self.assertEqual(merged.violations, whole.violations)


class RobotJvmFlagTests(unittest.TestCase):
    def test_serial_gc_and_c1_only_by_default(self) -> None:
        self.assertEqual(robot_jvm_flags({}), list(DEFAULT_ROBOT_JVM_FLAGS))
        self.assertIn("-XX:+UseSerialGC", DEFAULT_ROBOT_JVM_FLAGS)

    def test_the_flags_can_be_replaced_or_switched_off(self) -> None:
        self.assertEqual(robot_jvm_flags({"ARROWMAPPER_ROBOT_JVM_FLAGS": "-Xmx2g -XX:+UseG1GC"}), ["-Xmx2g", "-XX:+UseG1GC"])
        self.assertEqual(robot_jvm_flags({"ARROWMAPPER_ROBOT_JVM_FLAGS": ""}), [])

    def test_the_flags_come_before_the_jar(self) -> None:
        from validation.common.ro1_tools import robot_command

        with tempfile.TemporaryDirectory() as folder:
            jar = Path(folder) / "robot.jar"
            jar.write_bytes(b"x")
            command = robot_command({"ARROWMAPPER_ROBOT_JAR": str(jar), "ARROWMAPPER_JAVA_COMMAND": "java"})
        self.assertEqual(command[0], "java")
        self.assertLess(command.index("-XX:+UseSerialGC"), command.index("-jar"))


class PartialSeedSetTests(unittest.TestCase):
    def test_a_partial_seed_set_caps_the_verdict_at_pending(self) -> None:
        from validation.common.ro3 import cap_partial

        self.assertEqual(cap_partial("supported", False), "pending")
        self.assertEqual(cap_partial("partially_supported", False), "pending")
        self.assertEqual(cap_partial("not_supported", False), "not_supported")   # a failure is never hidden
        self.assertEqual(cap_partial("supported", True), "supported")

    def test_the_seed_set_is_read_from_the_effectiveness_metrics(self) -> None:
        from validation.common.ro3 import seed_set_complete

        with tempfile.TemporaryDirectory() as folder:
            self.assertTrue(seed_set_complete(folder))                          # no metrics yet
            (Path(folder) / "metrics.json").write_text(json.dumps({"metrics": {"registered_seed_set_complete": False}}), encoding="utf-8")
            self.assertFalse(seed_set_complete(folder))
            (Path(folder) / "metrics.json").write_text(json.dumps({"metrics": {}}), encoding="utf-8")
            self.assertTrue(seed_set_complete(folder))                          # evidence from before the key existed


class SchedulerLockTests(unittest.TestCase):
    def test_a_second_scheduler_for_the_same_objective_is_refused(self) -> None:
        import os

        with tempfile.TemporaryDirectory() as folder, mock.patch.object(shard_runner, "LOCK_BASE", Path(folder)):
            with shard_runner.SchedulerLock("ro9"):
                lock = Path(folder) / "arrowmapper-validation-ro9.scheduler.lock"
                self.assertEqual(lock.read_text(encoding="utf-8"), str(os.getpid()))
                lock.write_text(str(os.getppid()), encoding="utf-8")          # a live process that is not this one
                with self.assertRaises(RuntimeError):
                    with shard_runner.SchedulerLock("ro9"):
                        pass
                lock.write_text(str(os.getpid()), encoding="utf-8")
            self.assertFalse((Path(folder) / "arrowmapper-validation-ro9.scheduler.lock").exists())

    def test_a_lock_left_by_a_dead_process_is_taken_over(self) -> None:
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(shard_runner, "LOCK_BASE", Path(folder)):
            lock = Path(folder) / "arrowmapper-validation-ro9.scheduler.lock"
            lock.write_text("999999", encoding="utf-8")
            with shard_runner.SchedulerLock("ro9"):
                pass


if __name__ == "__main__":
    unittest.main()
