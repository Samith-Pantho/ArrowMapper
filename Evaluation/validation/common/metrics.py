"""Metric definitions used consistently across RO-specific evaluations."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Iterable


def safe_ratio(numerator: int | float, denominator: int | float) -> float | None:
    """Return a ratio, or None where a rate is undefined."""
    if denominator == 0:
        return None
    return numerator / denominator


def wilson_interval(successes: int, total: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Calculate a two-sided Wilson score interval (95% with the default z)."""
    if total <= 0:
        raise ValueError("total must be greater than zero")
    if successes < 0 or successes > total:
        raise ValueError("successes must be between zero and total")
    proportion = successes / total
    denominator = 1 + (z * z / total)
    centre = proportion + (z * z / (2 * total))
    margin = z * math.sqrt(
        (proportion * (1 - proportion) / total) + (z * z / (4 * total * total))
    )
    return ((centre - margin) / denominator, (centre + margin) / denominator)


@dataclass(frozen=True)
class BinaryClassification:
    true_positive: int = 0
    false_positive: int = 0
    false_negative: int = 0
    true_negative: int = 0

    def __post_init__(self) -> None:
        if any(value < 0 for value in asdict(self).values()):
            raise ValueError("confusion-matrix counts cannot be negative")

    @property
    def total(self) -> int:
        return sum(asdict(self).values())

    @property
    def precision(self) -> float | None:
        return safe_ratio(self.true_positive, self.true_positive + self.false_positive)

    @property
    def recall(self) -> float | None:
        return safe_ratio(self.true_positive, self.true_positive + self.false_negative)

    @property
    def false_positive_rate(self) -> float | None:
        return safe_ratio(self.false_positive, self.false_positive + self.true_negative)

    @property
    def accuracy(self) -> float | None:
        return safe_ratio(self.true_positive + self.true_negative, self.total)

    def as_dict(self) -> dict:
        result = asdict(self)
        result.update(
            precision=self.precision,
            recall=self.recall,
            false_positive_rate=self.false_positive_rate,
            accuracy=self.accuracy,
        )
        return result


def median_and_iqr(values: Iterable[float]) -> dict[str, float | int]:
    """Return count, median, Q1, Q3, and IQR using linear interpolation."""
    ordered = sorted(float(value) for value in values)
    if not ordered:
        raise ValueError("at least one observation is required")

    def percentile(probability: float) -> float:
        position = (len(ordered) - 1) * probability
        lower = math.floor(position)
        upper = math.ceil(position)
        if lower == upper:
            return ordered[lower]
        weight = position - lower
        return ordered[lower] * (1 - weight) + ordered[upper] * weight

    q1 = percentile(0.25)
    median = percentile(0.5)
    q3 = percentile(0.75)
    return {"count": len(ordered), "median": median, "q1": q1, "q3": q3, "iqr": q3 - q1}


def coverage(covered: Iterable[str], population: Iterable[str]) -> dict[str, object]:
    population_set = set(population)
    covered_set = set(covered)
    outside = covered_set - population_set
    missing = population_set - covered_set
    return {
        "population": len(population_set),
        "covered": len(covered_set & population_set),
        "rate": safe_ratio(len(covered_set & population_set), len(population_set)),
        "missing": sorted(missing),
        "outside_population": sorted(outside),
    }


def verdict(criteria: Iterable[bool], *, partial_when_some_pass: bool = True) -> str:
    """Apply the registered verdict vocabulary to already evaluated criteria."""
    results = list(criteria)
    if not results:
        return "out_of_scope"
    if all(results):
        return "supported"
    if partial_when_some_pass and any(results):
        return "partially_supported"
    return "not_supported"
