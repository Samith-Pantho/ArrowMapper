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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--units", type=int, required=True, help="independent units of work to run")
    parser.add_argument("--explain", action="store_true", help="print the figures behind the answer to stderr")
    args = parser.parse_args()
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
