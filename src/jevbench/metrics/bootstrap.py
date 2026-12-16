"""Bootstrap confidence intervals and paired comparisons, per section 10 of the plan."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np

N_BOOTSTRAP = 1000


@dataclass
class Interval:
    mean: float
    low: float
    high: float


def bootstrap_ci(
    values: Sequence[float],
    statistic: Callable[[np.ndarray], float] = np.mean,
    n: int = N_BOOTSTRAP,
    alpha: float = 0.05,
    seed: int = 42,
) -> Interval:
    data = np.asarray(values, dtype=float)
    if len(data) == 0:
        return Interval(0.0, 0.0, 0.0)
    rng = np.random.default_rng(seed)
    estimates = np.array(
        [statistic(data[rng.integers(0, len(data), len(data))]) for _ in range(n)]
    )
    low, high = np.quantile(estimates, [alpha / 2, 1 - alpha / 2])
    return Interval(float(statistic(data)), float(low), float(high))


def paired_difference_ci(
    a: Sequence[float],
    b: Sequence[float],
    n: int = N_BOOTSTRAP,
    alpha: float = 0.05,
    seed: int = 42,
) -> Interval:
    """CI for the mean of (a - b) over paired observations."""
    diff = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    return bootstrap_ci(diff, n=n, alpha=alpha, seed=seed)


def mcnemar(a_correct: Sequence[bool], b_correct: Sequence[bool]) -> dict[str, float]:
    """McNemar's test on paired correctness. Returns the discordant counts and chi-square statistic."""
    a = np.asarray(a_correct, dtype=bool)
    b = np.asarray(b_correct, dtype=bool)
    only_a = int((a & ~b).sum())
    only_b = int((~a & b).sum())
    discordant = only_a + only_b
    statistic = (abs(only_a - only_b) - 1) ** 2 / discordant if discordant else 0.0
    return {"only_a": only_a, "only_b": only_b, "statistic": float(statistic)}
