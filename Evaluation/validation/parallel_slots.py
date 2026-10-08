#!/usr/bin/env python3
"""How many isolated validation stacks this machine can run side by side.

Each stack is a database, a GraphDB and a backend of its own. What limits their number is
not one resource: the cores and the memory the host can spare both matter, and so does the
number of independent units of work there are to run. The answer is worked out from the
machine every time, so a larger host, or a larger Docker memory limit, gets more stacks
without any change here.

    python validation/parallel_slots.py --units 4        # prints one number, at least 1
"""

from __future__ import annotations

import argparse
import os
import subprocess
from pathlib import Path

# The share of the machine the stacks may use, so the host stays usable.
STACK_SHARE = 0.8
# What one stack asks of the host. GraphDB is the heavy part: about 125% of a core when busy
# and up to 400% while it drops a graph, and about 1.2 GiB resident in an RO4 run (its heap is
# capped at 4 GiB). The memory figure is a reservation, not a limit, and can be changed.
CORES_PER_STACK = 2.0
MEMORY_PER_STACK_GIB = 3.0


def available_cores() -> int:
    try:
        return max(1, len(os.sched_getaffinity(0)))
    except AttributeError:
        pass
    counter = getattr(os, "process_cpu_count", None)
    return max(1, (counter() if counter else None) or os.cpu_count() or 1)


def available_memory_gib() -> float | None:
    """Memory the stacks can still take, or None when the host does not say.

    The memory a container can use is the Docker limit, which on Windows is the WSL VM's, and
    what is free in that VM is what /proc/meminfo reports from inside WSL.
    """
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / (1024 * 1024)
    except (OSError, ValueError):
        pass
    try:
        result = subprocess.run(
            ["docker", "info", "--format", "{{.MemTotal}}"], capture_output=True, text=True, timeout=30, check=False
        )
        if result.returncode == 0 and result.stdout.strip().isdigit():
            return int(result.stdout.strip()) / (1024 ** 3)
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def stack_slots(
    units: int, *, cores: int | None = None, memory_gib: float | None = None, share: float = STACK_SHARE,
    cores_per_stack: float = CORES_PER_STACK, memory_per_stack_gib: float = MEMORY_PER_STACK_GIB,
) -> int:
    """The number of stacks to run at once: the smallest of what cores and memory allow and the units there are."""
    cores = available_cores() if cores is None else cores
    limits = [units, int(cores * share / cores_per_stack)]
    memory_gib = available_memory_gib() if memory_gib is None else memory_gib
    if memory_gib is not None:
        limits.append(int(memory_gib * share / memory_per_stack_gib))
    return max(1, min(limits))


# ---------------------------------------------------------------------------------------------
# Dynamic worker planning for the sharded studies (shard_runner.py)
#
# `stack_slots` above keeps its original figures; the planner below is what the sharded runner
# uses. It sizes the pool from what the machine has free *now*, takes a larger share of it, and
# reads every reservation from the environment so a host can be tuned without a code change.
# ---------------------------------------------------------------------------------------------

PLAN_SHARE = 0.9
# Resident memory of one stack was measured at about 1.3 GiB in an RO4 run (GraphDB 1.18, Postgres
# 0.05, backend 0.07); a 234-class template costs GraphDB more, so the reservation leaves headroom.
# shard_runner.py logs the peak it actually sees so this figure can be tightened from evidence.
PLAN_STACK_MEMORY_GIB = 2.0
PLAN_STACK_CORES = 2.0
# One ROBOT/HermiT JVM with a serial GC. Six at once were measured (5.1 min for the six-case wave);
# nothing wider has been, so the default core reservation caps a 20-core host at six processes.
# A running JVM peaked at 0.25 GiB working set (the case's Python and file cache add a little), so
# 0.75 GiB leaves threefold headroom; 1.5 GiB was a guess that, read against a host still holding
# the memory of just-removed stacks, sized the RO1 pool at 2 instead of 5.
PLAN_PROCESS_CORES = 3.0
PLAN_PROCESS_MEMORY_GIB = 0.75
# Docker's WSL VM keeps the memory of containers just removed for a while, so the first reading after
# a stage of stacks is too low. The pool is sized on the best of a few readings.
SETTLE_READINGS = 4
SETTLE_SECONDS = 4.0


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    value = float(raw)
    if value <= 0:
        raise ValueError(f"{name} must be greater than zero")
    return value


def docker_memory_limit_gib() -> float | None:
    """The memory Docker may hand to containers: the WSL VM's limit on Windows."""
    try:
        result = subprocess.run(
            ["docker", "info", "--format", "{{.MemTotal}}"], capture_output=True, text=True, timeout=30, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode == 0 and result.stdout.strip().isdigit():
        return int(result.stdout.strip()) / (1024 ** 3)
    return None


_UNITS = {"b": 1, "kib": 1024, "mib": 1024 ** 2, "gib": 1024 ** 3, "kb": 1000, "mb": 1000 ** 2, "gb": 1000 ** 3}


def docker_memory_used_gib() -> float:
    """Memory the containers already running (the ordinary application included) are using."""
    try:
        result = subprocess.run(
            ["docker", "stats", "--no-stream", "--format", "{{.MemUsage}}"],
            capture_output=True, text=True, timeout=60, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return 0.0
    if result.returncode != 0:
        return 0.0
    total = 0.0
    for line in result.stdout.splitlines():
        used = line.split("/")[0].strip().lower()
        for suffix in ("gib", "mib", "kib", "gb", "mb", "kb", "b"):
            if used.endswith(suffix):
                try:
                    total += float(used[: -len(suffix)]) * _UNITS[suffix]
                except ValueError:
                    pass
                break
    return total / (1024 ** 3)


def host_available_memory_gib() -> float | None:
    """Physical memory the host can still give a process (stack-free work runs on the host)."""
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / (1024 * 1024)
    except (OSError, ValueError):
        pass
    if os.name == "nt":
        import ctypes

        class _Status(ctypes.Structure):
            _fields_ = [
                ("length", ctypes.c_ulong), ("load", ctypes.c_ulong), ("total", ctypes.c_ulonglong),
                ("avail", ctypes.c_ulonglong), ("total_page", ctypes.c_ulonglong),
                ("avail_page", ctypes.c_ulonglong), ("total_virtual", ctypes.c_ulonglong),
                ("avail_virtual", ctypes.c_ulonglong), ("avail_extended", ctypes.c_ulonglong),
            ]

        status = _Status()
        status.length = ctypes.sizeof(_Status)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return status.avail / (1024 ** 3)
    return None


def settled_host_memory_gib(
    readings: int = SETTLE_READINGS, seconds: float = SETTLE_SECONDS, sleep=None, read=None,
) -> float | None:
    """The largest of several host readings, taken a few seconds apart (see SETTLE_READINGS)."""
    import time

    sleep = time.sleep if sleep is None else sleep
    read = host_available_memory_gib if read is None else read
    best = None
    for number in range(max(1, readings)):
        if number:
            sleep(seconds)
        value = read()
        if value is not None and (best is None or value > best):
            best = value
    return best


def plan_workers(
    units: int, kind: str = "stack", *, cores: int | None = None, memory_gib: float | None = None,
    share: float | None = None, max_workers: int | None = None, reserved_cores: float = 0.0,
) -> dict:
    """How many workers to run, and the figures that decided it.

    ``kind`` is ``stack`` (a Postgres + GraphDB + backend of its own; memory usually binds) or
    ``process`` (a host process such as ROBOT; cores bind). ``memory_gib`` overrides what the
    machine reports, which is how the tests exercise it. ``reserved_cores`` are cores other work (stacks
    already running) holds, taken off before the share is applied.
    """
    if kind not in {"stack", "process"}:
        raise ValueError("kind must be 'stack' or 'process'")
    share = _env_float("ARROWMAPPER_PARALLEL_SHARE", PLAN_SHARE) if share is None else share
    cores = available_cores() if cores is None else cores
    if kind == "stack":
        per_cores = _env_float("ARROWMAPPER_STACK_CORES", PLAN_STACK_CORES)
        per_memory = _env_float(
            "ARROWMAPPER_STACK_MEMORY_GIB", _env_float("ARROWMAPPER_RO4_STACK_MEMORY_GIB", PLAN_STACK_MEMORY_GIB)
        )
        if memory_gib is None:
            limit = docker_memory_limit_gib()
            memory_gib = None if limit is None else max(0.0, limit - docker_memory_used_gib())
    else:
        per_cores = _env_float("ARROWMAPPER_PROCESS_CORES", PLAN_PROCESS_CORES)
        per_memory = _env_float("ARROWMAPPER_PROCESS_MEMORY_GIB", PLAN_PROCESS_MEMORY_GIB)
        if memory_gib is None:
            memory_gib = settled_host_memory_gib()
    by_cores = int(max(0.0, cores * share - reserved_cores) / per_cores)
    by_memory = None if memory_gib is None else int(memory_gib * share / per_memory)
    limits = {"units": max(1, units), "cores": by_cores}
    if by_memory is not None:
        limits["memory"] = by_memory
    if max_workers is not None:
        limits["max_workers"] = max_workers
    workers = max(1, min(limits.values()))
    binding = min(limits, key=lambda name: limits[name])
    return {
        "kind": kind, "workers": workers, "binding": binding, "units": units, "cores": cores,
        "memory_gib": None if memory_gib is None else round(memory_gib, 2), "share": share,
        "per_worker_cores": per_cores, "per_worker_memory_gib": per_memory, "limits": limits,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--units", type=int, required=True, help="independent units of work to run")
    parser.add_argument("--explain", action="store_true", help="print the figures behind the answer to stderr")
    parser.add_argument("--plan", choices=("stack", "process"), help="use the dynamic planner and print its JSON")
    args = parser.parse_args()
    if args.plan:
        import json

        print(json.dumps(plan_workers(args.units, args.plan)))
        return 0
    memory_per_stack = float(os.environ.get("ARROWMAPPER_RO4_STACK_MEMORY_GIB", MEMORY_PER_STACK_GIB))
    slots = stack_slots(args.units, memory_per_stack_gib=memory_per_stack)
    if args.explain:
        import sys

        print(
            f"{available_cores()} cores, {available_memory_gib()} GiB available, {args.units} unit(s), "
            f"{STACK_SHARE:.0%} share, {CORES_PER_STACK} cores and {memory_per_stack} GiB per stack -> {slots}",
            file=sys.stderr,
        )
    print(slots)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
