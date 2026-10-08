#!/usr/bin/env python3
"""Run one objective as a pipeline of sequential workers, then merge what they produced.

A worker is one isolated stack (Postgres, GraphDB and a backend of its own) running the studies of its
share of the registered seeds one after another. How many workers there are is worked out from the
machine every time (``parallel_slots.plan_workers``: 90% of the cores and of the memory Docker has
free, never more than there are seeds). When the workers have all finished, each divided study is
merged into the single evidence file an undivided run would have written, and only then does the
pipeline move on, so a study that needs a merged file (RO4's invariants, RO3's metamorphic relations)
always sees the whole of it.

    python validation/shard_runner.py --ro ro2
    python validation/shard_runner.py --ro ro3 --seed-indexes 0,1,2     # 3 of the 10 seeds
    python validation/shard_runner.py --ro ro1 --dry-run               # show the plan, start nothing

Each objective is a short list of stages (``PIPELINES``): studies run once, studies divided by seed
over the stacks, and studies divided over host processes that need no stack (ROBOT). The result of a
divided study does not depend on the number of workers: seeds are measured one at a time on a store
holding only their own uploads, and every sample that is drawn across seeds is drawn over the whole
registered design before each worker keeps its share.

The log (``logs/<ro>/<ro>_scheduler.log``) says when each worker and each process started and when it
finished, and what the pool was sized from.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence

PACKAGE_ROOT = Path(__file__).resolve().parent
EVALUATION_ROOT = PACKAGE_ROOT.parent
sys.path.insert(0, str(EVALUATION_ROOT))

from validation import parallel_slots
from validation.common import sharding
from validation.common.ro4_log import current, event, run_logged

# The compose files build the backend and front end from ../backend and ../frontend-react relative to
# themselves, so a copy of the package elsewhere (a trial run, a test) points these at the originals.
COMPOSE_FILE = Path(os.environ.get("ARROWMAPPER_VALIDATION_COMPOSE_FILE") or EVALUATION_ROOT / "docker-compose.validation.yml")
COMPOSE_MULTI_OVERRIDE = Path(
    os.environ.get("ARROWMAPPER_VALIDATION_COMPOSE_OVERRIDE") or EVALUATION_ROOT / "docker-compose.validation.ro4-workers.yml"
)
LOG_BASE = PACKAGE_ROOT / "logs"
# Compose project names and container names are the same in every copy of the package, so the lock that
# keeps two schedulers of one objective apart is held in the host's temporary folder, not beside the logs.
LOCK_BASE = Path(tempfile.gettempdir())
# Host ports of worker i are the stack's base ports plus this block plus i; the block moves on when a
# port in it is taken, so a stack of the ordinary application or another run is never disturbed.
FIRST_PORT_BLOCK = 100
# Seeds that cost more than the rest are scheduled first so the workers finish together. RO3's first seed
# also emits the exhaustive tier-B cases (5,771 rows against 1,735), but the per-condition installs dominate
# a seed's time, so it measured 399 s against 276 to 352 s for the others: a weight of 1.4, not 3.3.
SEED_WEIGHTS = {"ro3": {0: 1.4}}


# ---------------------------------------------------------------------------------------------
# What each objective runs
# ---------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Single:
    """A study that runs once. ``stack`` studies use worker 0's stack."""

    study: str
    stack: bool = True
    # The front end is started on worker 0 only when this environment variable is "1" (RO1's browser check).
    frontend_env: str | None = None


@dataclass(frozen=True)
class ShardStudy:
    study: str
    kind: str = "plain"                 # "concurrency" runs once per backend configuration
    owner_flag: str | None = None       # given only to the worker that owns the first chosen seed
    frontend: bool = False


@dataclass(frozen=True)
class Shards:
    """Studies every worker runs over its seeds, back to back, then merges."""

    studies: tuple[ShardStudy, ...]


@dataclass(frozen=True)
class Processes:
    """A study divided over host processes (no stack): the units are positions in its sampled list."""

    study: str
    samples_per_seed: int = 2


PIPELINES: dict[str, list[Any]] = {
    "ro1": [
        Single("ro1_builder_workflow.py", frontend_env="ARROWMAPPER_RO1_BROWSER"),
        Single("ro1_competency_questions.py"),
        Shards((ShardStudy("ro1_all_class_roundtrip.py"),)),
        Processes("ro1_external_tool_checks.py"),
        Single("ro1_template_oracle.py", stack=False),
        Single("ro1_conformance_reasoning.py", stack=False),
        Single("ro1_semantics.py", stack=False),
    ],
    "ro2": [
        Shards((ShardStudy("ro2_selection_correctness.py"), ShardStudy("ro2_walkthrough_repeated.py", frontend=True))),
        Single("ro2_unit_entailment.py"),
        Single("ro2_klm_model.py", stack=False),
    ],
    "ro3": [
        Shards((ShardStudy("ro3_validation_effectiveness.py", owner_flag="--availability-control"),)),
        Shards((ShardStudy("ro3_metamorphic_relations.py"),)),
        Single("ro3_layer_ablation.py", stack=False),
        Single("ro3_shacl_differential.py", stack=False),
        Single("ro3_iri_differential.py"),
    ],
    "ro4": [
        Shards((
            ShardStudy("ro4_state_machine.py"), ShardStudy("ro4_validation_gate.py"),
            ShardStudy("ro4_transaction_failure.py"), ShardStudy("ro4_concurrent_save.py", kind="concurrency"),
        )),
        Single("ro4_invariants.py", stack=False),
    ],
    "ro5": [
        Shards((ShardStudy("ro5_comparison_metamorphic.py", owner_flag="--edge-fixture"), ShardStudy("ro5_export_contract.py"))),
        Single("ro5_export_privacy.py", stack=False),
        Single("ro5_independent_consumer.py", stack=False),
    ],
}


# ---------------------------------------------------------------------------------------------
# Splitting the seeds
# ---------------------------------------------------------------------------------------------

def partition(indexes: Sequence[int], workers: int, weights: Mapping[int, float] | None = None) -> list[list[int]]:
    """Share the seed positions out so the workers carry about the same load.

    The heaviest seed goes to the lightest worker first. Each group is sorted by position, so a worker
    always runs its seeds in registered order and the group holding the first seed is easy to name.
    """
    weights = weights or {}
    groups: list[list[int]] = [[] for _ in range(max(1, workers))]
    loads = [0.0] * len(groups)
    for index in sorted(indexes, key=lambda item: (-weights.get(item, 1.0), item)):
        target = loads.index(min(loads))
        groups[target].append(index)
        loads[target] += weights.get(index, 1.0)
    return [sorted(group) for group in groups if group]


def makespan(groups: Sequence[Sequence[int]], weights: Mapping[int, float] | None = None) -> float:
    weights = weights or {}
    return max((sum(weights.get(index, 1.0) for index in group) for group in groups), default=0.0)


def fewest_workers(indexes: Sequence[int], workers: int, weights: Mapping[int, float] | None = None) -> list[list[int]]:
    """The smallest pool that finishes no later than ``workers`` would.

    Ten seeds on six workers take two rounds, exactly as on five, so the sixth stack would sit idle and
    hold memory for nothing. The pool shrinks while the heaviest worker's load does not grow.
    """
    best = partition(indexes, workers, weights)
    target = makespan(best, weights)
    for smaller in range(len(best) - 1, 0, -1):
        candidate = partition(indexes, smaller, weights)
        if makespan(candidate, weights) <= target:
            best = candidate
        else:
            break
    return best


def process_groups(positions: Sequence[int], workers: int) -> list[list[int]]:
    """Deal sampled-case positions out round-robin, so neighbours (one seed's pair) land on different workers."""
    groups: list[list[int]] = [[] for _ in range(max(1, workers))]
    for number, position in enumerate(positions):
        groups[number % len(groups)].append(position)
    return [group for group in groups if group]


def indexes_text(indexes: Sequence[int]) -> str:
    return ",".join(str(index) for index in indexes)


# ---------------------------------------------------------------------------------------------
# One stack
# ---------------------------------------------------------------------------------------------

def _free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(0.3)
        return probe.connect_ex(("127.0.0.1", port)) != 0


def allocate_ports(count: int, taken: set[int]) -> list[int]:
    """One free port-block offset per worker; a block is used only when all four of its ports are free."""
    offsets: list[int] = []
    offset = FIRST_PORT_BLOCK
    while len(offsets) < count:
        ports = {55432 + offset, 7300 + offset, 8100 + offset, 5100 + offset}
        if not ports & taken and all(_free(port) for port in ports):
            offsets.append(offset)
            taken |= ports
        offset += 1
        if offset > FIRST_PORT_BLOCK + 400:
            raise RuntimeError("no free port block for the validation workers")
    return offsets


@dataclass
class Worker:
    index: int
    ro: str
    seeds: list[int]
    offset: int
    work_dir: Path
    services: str
    env: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        number = self.ro[2:]
        suffix = f"_ro{number}_s{self.index}"
        self.project = f"arrowmapper-validation-ro{number}-w{self.index}"
        self.env = {
            **os.environ,
            "ARROWMAPPER_VALIDATION_MODE": "1",
            "ARROWMAPPER_VALIDATION_NAME_SUFFIX": suffix,
            "ARROWMAPPER_VALIDATION_POSTGRES_PORT": str(55432 + self.offset),
            "ARROWMAPPER_VALIDATION_GRAPHDB_PORT": str(7300 + self.offset),
            "ARROWMAPPER_VALIDATION_BACKEND_PORT": str(8100 + self.offset),
            "ARROWMAPPER_VALIDATION_FRONTEND_PORT": str(5100 + self.offset),
            "ARROWMAPPER_VALIDATION_BACKEND_CONTAINER": f"arrow_mapper_validation_test_backend{suffix}",
            "ARROWMAPPER_VALIDATION_DATABASE_URL": (
                f"postgresql://arrow_mapper_test:arrow_mapper_test_pass@localhost:{55432 + self.offset}"
                "/arrow_mapper_validation_test"
            ),
            "ARROWMAPPER_VALIDATION_API_URL": f"http://localhost:{8100 + self.offset}",
            "ARROWMAPPER_VALIDATION_FRONTEND_URL": f"http://localhost:{5100 + self.offset}",
            "ARROWMAPPER_VALIDATION_GRAPHDB_URL": f"http://localhost:{7300 + self.offset}",
            "ARROWMAPPER_VALIDATION_PCA_RDL_REPOSITORY": "pca_rdl_validation_test",
            "ARROWMAPPER_VALIDATION_FIXTURE_RECORD": str(self.work_dir / f"fixtures-w{self.index}.json"),
            "ARROWMAPPER_RO4_BACKEND_WORKERS": "1",
            "ARROWMAPPER_RO4_STABLE_BLANK_NODES": "1",
            "ARROWMAPPER_SHARD_ID": str(self.index),
            "PYTHONPATH": str(EVALUATION_ROOT) + (os.pathsep + os.environ["PYTHONPATH"] if os.environ.get("PYTHONPATH") else ""),
        }

    def compose(self, *arguments: str, multi: bool = False, timeout: float = 900.0) -> subprocess.CompletedProcess:
        files = ["-f", str(COMPOSE_FILE)] + (["-f", str(COMPOSE_MULTI_OVERRIDE)] if multi else [])
        return subprocess.run(
            ["docker", "compose", "-p", self.project, *files, "--profile", "validation", *arguments],
            env=self.env, capture_output=True, text=True, timeout=timeout, check=False,
        )

    def up(self) -> None:
        self.compose("down", "--volumes", "--remove-orphans")
        started = self.compose("up", "-d", "--build", "--wait", "--wait-timeout", "300", *self.services.split())
        if started.returncode != 0:
            raise RuntimeError(f"worker {self.index}: stack did not start: {(started.stderr or started.stdout)[-600:]}")
        seeded = subprocess.run(
            [sys.executable, str(PACKAGE_ROOT / "seed_test_data.py")], env=self.env, capture_output=True, text=True,
            check=False,
        )
        if seeded.returncode != 0:
            raise RuntimeError(f"worker {self.index}: seeding failed: {(seeded.stderr or seeded.stdout)[-600:]}")

    def down(self) -> None:
        self.compose("down", "--volumes", "--remove-orphans")

    def recreate_backend(self, mode: str) -> None:
        workers = "4" if mode == "multi" else "1"
        self.env["ARROWMAPPER_RO4_BACKEND_WORKERS"] = workers
        event(f"worker {self.index}: restarting the backend with {workers} uvicorn worker(s)")
        result = self.compose(
            "up", "-d", "--no-deps", "--force-recreate", "--wait", "--wait-timeout", "300", "backend",
            multi=(mode == "multi"),
        )
        if result.returncode != 0:
            raise RuntimeError(f"worker {self.index}: backend restart failed: {(result.stderr or result.stdout)[-600:]}")

    def environment(self, sharded: bool) -> dict[str, str]:
        """The worker's environment. Only a divided study carries the shard id, which gives it a log of its own."""
        env = dict(self.env)
        if not sharded:
            env.pop("ARROWMAPPER_SHARD_ID", None)
        return env

    def run(self, command: Sequence[str], label: str, *, sharded: bool = False) -> int:
        """Run one study command on this worker's stack; its output goes to a file next to the shards."""
        output = self.work_dir / f"{label}.w{self.index}.out"
        with output.open("w", encoding="utf-8", errors="replace") as handle:
            return subprocess.run(
                list(command), env=self.environment(sharded), stdout=handle, stderr=subprocess.STDOUT, check=False
            ).returncode


# ---------------------------------------------------------------------------------------------
# The pipeline
# ---------------------------------------------------------------------------------------------

def needs_stack(stage: Any) -> bool:
    return isinstance(stage, Shards) or (isinstance(stage, Single) and stage.stack)


def study_command(study: str, *arguments: str) -> list[str]:
    return [sys.executable, str(PACKAGE_ROOT / study), *arguments]


class MemoryWatcher:
    """Records the most memory Docker's containers used while a stage ran, so the per-stack reservation can be tuned."""

    def __init__(self, interval: float = 30.0) -> None:
        self.interval, self.peak = interval, 0.0
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, daemon=True)

    def _loop(self) -> None:
        while not self._stop.wait(self.interval):
            try:
                self.peak = max(self.peak, parallel_slots.docker_memory_used_gib())
            except Exception:  # noqa: BLE001 - a failed sample must never stop the run
                pass

    def __enter__(self) -> "MemoryWatcher":
        self._thread.start()
        return self

    def __exit__(self, *_: Any) -> None:
        self._stop.set()
        self._thread.join(timeout=5)


def _process_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes

        handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        ctypes.windll.kernel32.CloseHandle(handle)
        return True
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


class SchedulerLock:
    """One scheduler per objective at a time.

    Two pipelines of the same objective would use the same Compose projects and ports, and the second
    one's `down` would remove the first one's stacks from under it. That holds for a second copy of the
    package too (a trial run in another folder), so the lock is host-wide.
    """

    def __init__(self, ro: str) -> None:
        self.path = LOCK_BASE / f"arrowmapper-validation-{ro}.scheduler.lock"

    def __enter__(self) -> "SchedulerLock":
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.is_file():
            try:
                other = int(self.path.read_text(encoding="utf-8").strip() or 0)
            except ValueError:
                other = 0
            if other and other != os.getpid() and _process_alive(other):
                raise RuntimeError(f"another scheduler for this objective is already running (pid {other}): {self.path}")
        self.path.write_text(str(os.getpid()), encoding="utf-8")
        return self

    def __exit__(self, *_: Any) -> None:
        try:
            if self.path.read_text(encoding="utf-8").strip() == str(os.getpid()):
                self.path.unlink()
        except OSError:
            pass


class Pipeline:
    def __init__(self, ro: str, seed_indexes: list[int], args: argparse.Namespace) -> None:
        self.ro, self.args = ro, args
        self.number = ro[2:]
        self.seed_indexes = seed_indexes
        self.shard_dir = LOG_BASE / ro / "shards"
        self.workers: list[Worker] = []
        self.plain_env: dict[str, str] = {**os.environ, "PYTHONPATH": str(EVALUATION_ROOT)}
        self.failed = False
        self.stages = PIPELINES[ro]
        self.sharded_frontend = any(
            isinstance(stage, Shards) and any(item.frontend for item in stage.studies) for stage in self.stages
        )
        self.single_frontend = any(
            isinstance(stage, Single) and stage.frontend_env and os.environ.get(stage.frontend_env) == "1"
            for stage in self.stages
        )

    def services_for(self, index: int) -> str:
        """Every worker needs the backend; the front end only where a browser will be pointed at it."""
        return "backend frontend" if self.sharded_frontend or (self.single_frontend and index == 0) else "backend"

    # ----- sizing -----------------------------------------------------------------------------

    def reserved_cores(self) -> float:
        return len(self.workers) * parallel_slots._env_float("ARROWMAPPER_STACK_CORES", parallel_slots.PLAN_STACK_CORES)

    def size(self, units: int, kind: str, reserved_cores: float = 0.0) -> dict[str, Any]:
        cap = self.args.max_workers
        plan = parallel_slots.plan_workers(units, kind, max_workers=cap, reserved_cores=reserved_cores)
        event(
            f"sizing the {kind} pool", workers=plan["workers"], limited_by=plan["binding"], units=units,
            cores=plan["cores"], memory_gib=plan["memory_gib"], share=f"{plan['share']:.0%}",
            per_worker_cores=plan["per_worker_cores"], per_worker_memory_gib=plan["per_worker_memory_gib"],
            **({"reserved_by_stacks": reserved_cores} if reserved_cores else {}),
        )
        return plan

    # ----- stacks -----------------------------------------------------------------------------

    def start_workers(self) -> None:
        plan = self.size(len(self.seed_indexes), "stack")
        groups = fewest_workers(self.seed_indexes, plan["workers"], SEED_WEIGHTS.get(self.ro))
        if len(groups) < plan["workers"]:
            event("pool reduced: the heaviest worker's load would not shrink with more", workers=len(groups),
                  planned=plan["workers"])
        self.shard_dir.mkdir(parents=True, exist_ok=True)
        offsets = allocate_ports(len(groups), set())
        self.workers = [
            Worker(index, self.ro, group, offsets[index], self.shard_dir, self.services_for(index))
            for index, group in enumerate(groups)
        ]
        event(f"{len(self.workers)} sequential worker(s) starting", ro=self.ro.upper(), groups=json.dumps(groups))
        if self.args.dry_run:
            return
        started = time.monotonic()
        with ThreadPoolExecutor(max_workers=len(self.workers)) as pool:
            futures = [pool.submit(self._bring_up, worker) for worker in self.workers]
            for future in futures:
                future.result()
        event(f"{len(self.workers)} worker stack(s) ready", seconds=round(time.monotonic() - started))

    def _bring_up(self, worker: Worker) -> None:
        begun = time.monotonic()
        worker.up()
        event(
            f"worker {worker.index} started", seeds=indexes_text(worker.seeds), project=worker.project,
            api_port=8100 + worker.offset, graphdb_port=7300 + worker.offset, seconds=round(time.monotonic() - begun),
        )

    def stop_workers(self) -> None:
        if not self.workers:
            return
        if self.workers:
            self.plain_env = self.workers[0].environment(False)
        if self.args.keep_stacks or self.args.dry_run:
            self.workers = []
            return
        with ThreadPoolExecutor(max_workers=len(self.workers)) as pool:
            list(pool.map(lambda worker: worker.down(), self.workers))
        event(f"{len(self.workers)} worker stack(s) removed")
        self.workers = []

    # ----- stages -----------------------------------------------------------------------------

    def run(self) -> int:
        began = time.monotonic()
        if self.shard_dir.exists():
            for stale in self.shard_dir.glob("*"):
                if stale.is_file():
                    stale.unlink()
        try:
            if any(needs_stack(stage) for stage in self.stages):
                self.start_workers()
            overlapped: threading.Thread | None = None
            for position, stage in enumerate(self.stages):
                if self.failed:
                    break
                if self.overlaps(position):
                    # Stack-free work (ROBOT) takes the cores the stacks leave free while they work.
                    overlapped = threading.Thread(target=self._overlapped, args=(self.stages[position + 1],))
                    overlapped.start()
                if isinstance(stage, Single):
                    self.run_single(stage)
                elif isinstance(stage, Shards):
                    self.run_shards(stage)
                elif isinstance(stage, Processes):
                    if overlapped is not None:
                        overlapped.join()
                        overlapped = None
                    else:
                        self.run_processes(stage)
        finally:
            self.stop_workers()
        wall = round(time.monotonic() - began)
        event(
            f"{self.ro.upper()} pipeline {'FAILED' if self.failed else 'finished'}", workers=len(self.workers),
            wall_s=wall,
        )
        return 1 if self.failed else 0

    def overlaps(self, position: int) -> bool:
        """Whether the stack-free stage that follows this one runs beside it (ARROWMAPPER_OVERLAP_PROCESSES=1)."""
        return (
            os.environ.get("ARROWMAPPER_OVERLAP_PROCESSES") == "1" and bool(self.workers)
            and isinstance(self.stages[position], Shards)
            and position + 1 < len(self.stages) and isinstance(self.stages[position + 1], Processes)
        )

    def _overlapped(self, stage: Processes) -> None:
        try:
            self.run_processes(stage, overlap=True)
        except Exception as error:  # a thread's exception would otherwise vanish
            event(f"{stage.study} failed beside the workers: {error}")
            self.failed = True

    def _clean(self) -> None:
        """Studies that measure what the store offers need a store with nothing but their own uploads."""
        if self.args.dry_run:
            return
        for worker in self.workers:
            worker.run(study_command("clear_validation_graphs.py"), "clear_graphs")

    def run_single(self, stage: Single) -> None:
        command = study_command(stage.study)
        event(f"{stage.study} started (single process)")
        if self.args.dry_run:
            event("would run", command=" ".join(command))
            return
        began = time.monotonic()
        if stage.stack:
            code = self.workers[0].run(command, stage.study)
        else:
            env = self.workers[0].environment(False) if self.workers else self.plain_env
            code = subprocess.run(command, env=env, check=False).returncode
        self._finished(stage.study, code, began)

    def _finished(self, name: str, code: int, began: float) -> None:
        event(f"{name} finished", exit=code, seconds=round(time.monotonic() - began))
        if code != 0:
            self.failed = True

    def run_shards(self, stage: Shards) -> None:
        first_index = min(self.seed_indexes)
        self._clean()
        label = " + ".join(item.study.removesuffix(".py") for item in stage.studies)
        event(f"{len(self.workers)} sequential process(es) started", stage=label)
        began = time.monotonic()
        results: dict[int, int] = {}
        with MemoryWatcher() as watcher, ThreadPoolExecutor(max_workers=len(self.workers)) as pool:
            futures = {
                worker.index: pool.submit(self._worker_chain, worker, stage, worker.seeds[0] == first_index)
                for worker in self.workers
            }
            for index, future in futures.items():
                results[index] = future.result()
        event(
            f"{len(self.workers)} sequential process(es) finished", stage=label,
            exit=json.dumps(results), seconds=round(time.monotonic() - began),
            docker_memory_peak_gib=round(watcher.peak, 1),
        )
        if any(code != 0 for code in results.values()):
            self.failed = True
            return
        for item in stage.studies:
            self.merge(item.study)

    def _worker_chain(self, worker: Worker, stage: Shards, owns_first: bool) -> int:
        for item in stage.studies:
            if item.kind == "concurrency":
                modes = ("single", "multi")
            else:
                modes = (None,)
            for mode in modes:
                arguments = ["--seed-indexes", indexes_text(worker.seeds), "--shard-out", str(self.shard_dir)]
                if mode:
                    arguments += ["--mode", mode]
                    if mode == "multi" and not self.args.dry_run:
                        worker.recreate_backend("multi")
                if item.owner_flag and owns_first:
                    arguments.append(item.owner_flag)
                command = study_command(item.study, *arguments)
                label = item.study.removesuffix(".py") + (f".{mode}" if mode else "")
                event(f"worker {worker.index}: {label} started", seeds=indexes_text(worker.seeds))
                began = time.monotonic()
                if self.args.dry_run:
                    event("would run", command=" ".join(command))
                    continue
                code = worker.run(command, label, sharded=True)
                event(f"worker {worker.index}: {label} finished", exit=code, seconds=round(time.monotonic() - began))
                if code != 0:
                    self._restore_backend(worker)
                    return code
            if item.kind == "concurrency" and not self.args.dry_run:
                self._restore_backend(worker)
        return 0

    def _restore_backend(self, worker: Worker) -> None:
        if worker.env.get("ARROWMAPPER_RO4_BACKEND_WORKERS") != "1":
            try:
                worker.recreate_backend("single")
            except RuntimeError as error:
                event(str(error))

    def merge(self, study: str) -> None:
        command = study_command(study, "--merge-from", str(self.shard_dir))
        event(f"merging {study}")
        if self.args.dry_run:
            event("would run", command=" ".join(command))
            return
        began = time.monotonic()
        env = self.workers[0].environment(False) if self.workers else self.plain_env
        code = subprocess.run(command, env=env, check=False).returncode
        # A merge's exit code is the study's own verdict (1 for not_supported), exactly as an undivided run.
        event(f"merged {study}", exit=code, seconds=round(time.monotonic() - began))
        if code != 0:
            self.failed = True

    def run_processes(self, stage: Processes, overlap: bool = False) -> None:
        positions = [
            index * stage.samples_per_seed + offset
            for index in sorted(self.seed_indexes) for offset in range(stage.samples_per_seed)
        ]
        plan = self.size(len(positions), "process", reserved_cores=self.reserved_cores() if overlap else 0.0)
        # Six cases take two rounds on three processes and on five alike, so the extra two would only hold memory.
        rounds = -(-len(positions) // plan["workers"])
        groups = process_groups(positions, -(-len(positions) // rounds))
        env = dict(self.plain_env)
        event(f"{len(groups)} sequential process(es) started", stage=stage.study.removesuffix(".py"), positions=json.dumps(groups))
        began = time.monotonic()
        if self.args.dry_run:
            event("would run", command=" ".join(study_command(stage.study, "--prepare", "--shard-out", str(self.shard_dir))))
            return
        prepared = subprocess.run(
            study_command(stage.study, "--prepare", "--shard-out", str(self.shard_dir)), env=env, check=False
        ).returncode
        if prepared != 0:
            event(f"{stage.study} --prepare failed", exit=prepared)
            self.failed = True
            return

        def one(number: int, group: list[int]) -> int:
            worker_env = {**env, "ARROWMAPPER_SHARD_ID": str(number)}
            output = self.shard_dir / f"{stage.study.removesuffix('.py')}.p{number}.out"
            started = time.monotonic()
            event(f"process {number} started", positions=indexes_text(group))
            with output.open("w", encoding="utf-8", errors="replace") as handle:
                code = subprocess.run(
                    study_command(stage.study, "--sample-positions", indexes_text(group), "--shard-out", str(self.shard_dir)),
                    env=worker_env, stdout=handle, stderr=subprocess.STDOUT, check=False,
                ).returncode
            event(f"process {number} finished", exit=code, seconds=round(time.monotonic() - started))
            return code

        with ThreadPoolExecutor(max_workers=len(groups)) as pool:
            codes = list(pool.map(lambda pair: one(*pair), enumerate(groups)))
        event(
            f"{len(groups)} sequential process(es) finished", stage=stage.study.removesuffix(".py"),
            exit=json.dumps(codes), seconds=round(time.monotonic() - began),
        )
        if any(code != 0 for code in codes):
            self.failed = True
            return
        self.merge(stage.study)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ro", required=True, choices=sorted(PIPELINES), help="the objective to run")
    parser.add_argument("--seed-indexes", default=None, help="run only these positions of the registered seeds")
    parser.add_argument("--max-workers", type=int, default=None, help="never start more workers than this")
    parser.add_argument("--keep-stacks", action="store_true", help="leave the worker stacks running afterwards")
    parser.add_argument("--dry-run", action="store_true", help="work out the plan and print it; start nothing")
    args = parser.parse_args()
    registered = json.loads((PACKAGE_ROOT / "config" / "seeds.yaml").read_text(encoding="utf-8"))["groups"][args.ro]
    chosen = sharding.parse_indexes(args.seed_indexes, len(registered))
    indexes = list(range(len(registered))) if chosen is None else chosen
    def body() -> int:
        if args.dry_run:
            return Pipeline(args.ro, indexes, args).run()
        with SchedulerLock(args.ro):
            return Pipeline(args.ro, indexes, args).run()

    return run_logged(f"{args.ro}_scheduler", body)


if __name__ == "__main__":
    raise SystemExit(main())
