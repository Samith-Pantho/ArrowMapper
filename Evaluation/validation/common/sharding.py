"""Running a study on part of its registered seeds, and putting the parts back together.

A shardable study accepts three optional arguments (see ``add_arguments``):

    --seed-indexes 0,3,6   run only these seeds (positions in the study's registered seed list)
    --shard-out DIR        collect only: write what the loop produced to DIR and stop
    --merge-from DIR       do not touch a stack: read every shard in DIR, then aggregate and write
                           the evidence exactly as an undivided run would

With none of them the study behaves as it always has. The aggregation code is shared by the
undivided run and the merge, so a sharded run reaches its metrics and verdict through the same
lines as a sequential one; only the loop that produces the raw per-seed data is divided.

A shard file is raw data, not evidence. Shards are written outside ``outputs/`` so that
``finalize_outputs.discover_evidence`` can never mistake one for a study result.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any, Iterable, Sequence

from validation.common.evidence import write_json_atomic

SHARD_ID_ENVIRONMENT = "ARROWMAPPER_SHARD_ID"


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--seed-indexes", default=None,
        help="comma-separated positions in the registered seed list; run only these seeds",
    )
    parser.add_argument(
        "--shard-out", default=None,
        help="directory to write this worker's raw results to, instead of writing evidence",
    )
    parser.add_argument(
        "--merge-from", default=None,
        help="directory of shard files to merge into the evidence; needs no stack",
    )


def parse_indexes(text: str | None, total: int) -> list[int] | None:
    """``None`` means every seed. Positions must be unique and inside the registered list."""
    if text is None or not str(text).strip():
        return None
    indexes = [int(part) for part in str(text).split(",") if part.strip() != ""]
    if len(set(indexes)) != len(indexes):
        raise ValueError(f"--seed-indexes repeats a position: {text}")
    bad = [index for index in indexes if not 0 <= index < total]
    if bad:
        raise ValueError(f"--seed-indexes {bad} outside 0..{total - 1}")
    return sorted(indexes)


def select(all_seeds: Sequence[int], text: str | None) -> list[tuple[int, int]]:
    """``[(global_position, seed)]`` for the chosen seeds, in registered order.

    ``global_position`` is the 1-based position in the *full* list. Studies whose cases depend on
    where a seed sits (RO3's per-seed case indexes, the first-seed extras) must use it, not the
    position within the shard.
    """
    indexes = parse_indexes(text, len(all_seeds))
    chosen = range(len(all_seeds)) if indexes is None else indexes
    return [(index + 1, all_seeds[index]) for index in chosen]


def shard_id() -> str:
    return os.environ.get(SHARD_ID_ENVIRONMENT, "").strip() or "0"


def shard_path(directory: Path | str, study: str, suffix: str = "") -> Path:
    name = f"{study}{('.' + suffix) if suffix else ''}.shard-{shard_id()}.json"
    return Path(directory) / name


def write_shard(directory: Path | str, study: str, data: Any, *, seeds: Iterable[int], suffix: str = "") -> Path:
    path = shard_path(directory, study, suffix)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"study": study, "shard": shard_id(), "seeds": [int(seed) for seed in seeds], "data": data}
    return write_json_atomic(path, payload)


def read_shards(directory: Path | str, study: str, suffix: str = "") -> list[dict[str, Any]]:
    """Every shard of ``study`` in ``directory``, ordered by the first seed each one ran."""
    pattern = f"{study}{('.' + suffix) if suffix else ''}.shard-*.json"
    shards = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(Path(directory).glob(pattern))]
    if not shards:
        raise FileNotFoundError(f"no shard files matching {pattern} in {directory}")
    shards.sort(key=lambda shard: (shard["seeds"][0] if shard["seeds"] else 0, shard["shard"]))
    return shards


def merged_seeds(shards: Sequence[dict[str, Any]]) -> list[int]:
    seeds = [seed for shard in shards for seed in shard["seeds"]]
    if len(set(seeds)) != len(seeds):
        duplicates = sorted({seed for seed in seeds if seeds.count(seed) > 1})
        raise RuntimeError(f"shards ran the same seed twice: {duplicates}")
    return seeds


def order_by_seed(items: Iterable[dict[str, Any]], registered: Sequence[int], key: str = "seed") -> list[dict[str, Any]]:
    """Put per-seed records back in registered seed order, whatever order the shards arrived in."""
    rank = {seed: position for position, seed in enumerate(registered)}
    return sorted(items, key=lambda item: rank[int(item[key])])


def is_complete(seeds_run: Sequence[int], registered: Sequence[int]) -> bool:
    return sorted(int(seed) for seed in seeds_run) == sorted(int(seed) for seed in registered)
