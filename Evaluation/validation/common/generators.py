"""Deterministic helpers shared by the synthetic evaluation generators."""

from __future__ import annotations

import hashlib
import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence, TypeVar

T = TypeVar("T")


def load_seed_config(path: Path | str) -> dict:
    """Load the JSON-compatible YAML seed configuration."""
    with Path(path).open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data.get("master_seed"), int):
        raise ValueError("seed configuration requires an integer master_seed")
    if not isinstance(data.get("groups"), dict):
        raise ValueError("seed configuration requires a groups object")
    return data


def derive_seed(master_seed: int, namespace: str, index: int = 0) -> int:
    """Derive a stable 64-bit seed without relying on Python's salted hash()."""
    material = f"{master_seed}:{namespace}:{index}".encode("utf-8")
    return int.from_bytes(hashlib.sha256(material).digest()[:8], "big")


def seeded_rng(seed: int) -> random.Random:
    """Return an isolated pseudo-random generator for one evaluation run."""
    return random.Random(seed)


def stable_sample(population: Iterable[T], size: int, seed: int) -> list[T]:
    """Sample from a canonically ordered population, independent of input order."""
    ordered = sorted(population, key=lambda value: str(value))
    if size < 0 or size > len(ordered):
        raise ValueError(f"sample size {size} is outside population 0..{len(ordered)}")
    return seeded_rng(seed).sample(ordered, size)


def shuffled(values: Sequence[T], seed: int) -> list[T]:
    """Return a reproducibly shuffled copy."""
    result = list(values)
    seeded_rng(seed).shuffle(result)
    return result


@dataclass(frozen=True)
class SeedBook:
    """Validated access to registered seed groups."""

    master_seed: int
    groups: dict[str, tuple[int, ...]]

    @classmethod
    def from_file(cls, path: Path | str) -> "SeedBook":
        data = load_seed_config(path)
        groups: dict[str, tuple[int, ...]] = {}
        seen: set[int] = set()
        for name, raw_seeds in data["groups"].items():
            if not isinstance(raw_seeds, list) or not raw_seeds:
                raise ValueError(f"seed group {name!r} must be a non-empty list")
            seeds = tuple(raw_seeds)
            if any(not isinstance(seed, int) for seed in seeds):
                raise ValueError(f"seed group {name!r} contains a non-integer seed")
            duplicates = seen.intersection(seeds)
            if duplicates:
                raise ValueError(f"seeds must be unique across groups: {sorted(duplicates)}")
            seen.update(seeds)
            groups[name] = seeds
        return cls(master_seed=data["master_seed"], groups=groups)

    def for_group(self, name: str) -> tuple[int, ...]:
        try:
            return self.groups[name]
        except KeyError as exc:
            raise KeyError(f"unknown seed group: {name}") from exc
