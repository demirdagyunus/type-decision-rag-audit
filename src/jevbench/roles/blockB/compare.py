"""Paired, metric-matched comparison of each model against Jev.

Three things make the comparison fair:

- Invalid or failed outputs count as wrong instead of being dropped, so a model that
  fails on hard items is not scored on an easier subset.
- Both models are scored on the same units (queries for ranking and filtering, answers
  for groundedness, examples otherwise), and the interval resamples those units and
  recomputes the role's own metric, so the CI is for the number in the table.
- The verdict separates "no difference found" from "equivalent": equivalence needs the
  90% interval of the difference inside ±margin (two one-sided tests at 5%).
"""

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from jevbench.logging.schema import CallLog
from jevbench.roles.blockB.metrics import quality_of

N_BOOTSTRAP = 1000
WORST_SCORE = 1e6
A3B_CLASSES = ("simple", "multi_hop")
UNIT_KEY = {"a1_rerank": "query_id", "a2_filter": "query_id", "a5_groundedness": "answer_id"}


def unit_of(role: str, row: CallLog) -> str:
    key = UNIT_KEY.get(role)
    return str(row.meta[key]) if key else row.example_id


def _wrong(role: str, row: CallLog) -> CallLog:
    gold = row.gold_label
    meta = dict(row.meta)
    if role == "a1_rerank":
        relevant = int(gold or 0) > 0
        meta["score"] = -WORST_SCORE if relevant else WORST_SCORE
        meta["positive_prob"] = 0.0 if relevant else 1.0
        decision = "false" if relevant else "true"
    elif isinstance(gold, bool):
        decision = "false" if gold else "true"
        meta["positive_prob"] = 0.0 if gold else 1.0
    else:
        decision = next(label for label in A3B_CLASSES if label != str(gold))
        meta["positive_prob"] = 0.0
    return row.model_copy(update={
        "valid_output": True, "decision": decision, "probabilities": {decision: 1.0}, "meta": meta,
    })


def penalise_invalid(role: str, rows: list[CallLog]) -> list[CallLog]:
    """Replace invalid rows by the wrong answer, so they lower the score instead of vanishing."""
    needs_prob = role not in ("a1_rerank", "a3b")
    out = []
    for row in rows:
        usable = row.valid_output and (not needs_prob or row.meta.get("positive_prob") is not None)
        out.append(row if usable or row.gold_label is None else _wrong(role, row))
    return out


def _by_unit(role: str, rows: list[CallLog]) -> dict[str, list[CallLog]]:
    grouped: dict[str, list[CallLog]] = defaultdict(list)
    for row in rows:
        grouped[unit_of(role, row)].append(row)
    return grouped


def _relabel(role: str, rows: list[CallLog], copy: int) -> list[CallLog]:
    """A resampled duplicate needs its own unit id, or ranking and per-answer metrics merge it."""
    key = UNIT_KEY.get(role)
    out = []
    for row in rows:
        update: dict = {"example_id": f"{row.example_id}#{copy}"}
        if key:
            update["meta"] = {**row.meta, key: f"{row.meta[key]}#{copy}"}
        out.append(row.model_copy(update=update))
    return out


def _metric(role: str, model: str) -> Callable[[list[CallLog]], float | None]:
    def compute(rows: list[CallLog]) -> float | None:
        quality = quality_of(role, rows).get(model)
        return quality.value if quality else None
    return compute


def _resample(role: str, units: list[str], groups: list[dict[str, list[CallLog]]],
              metrics: list[Callable[[list[CallLog]], float | None]], n: int, seed: int) -> list[list[float]]:
    rng = np.random.default_rng(seed)
    draws: list[list[float]] = [[] for _ in metrics]
    for _ in range(n):
        picked = rng.integers(0, len(units), len(units))
        values = []
        for group, metric in zip(groups, metrics, strict=True):
            sample = [row for copy, index in enumerate(picked)
                      for row in _relabel(role, group[units[index]], copy)]
            values.append(metric(sample))
        if all(value is not None for value in values):
            for store, value in zip(draws, values, strict=True):
                store.append(float(value))  # type: ignore[arg-type]
    return draws


@dataclass
class QualityInterval:
    value: float
    low: float
    high: float
    units: int


def quality_interval(role: str, rows: list[CallLog], model: str, n: int = N_BOOTSTRAP,
                     seed: int = 42) -> QualityInterval | None:
    """The role's metric with invalid outputs counted as wrong, and a cluster-bootstrap 95% CI."""
    penalised = penalise_invalid(role, rows)
    metric = _metric(role, model)
    value = metric(penalised)
    if value is None:
        return None
    groups = _by_unit(role, penalised)
    units = sorted(groups)
    (draws,) = _resample(role, units, [groups], [metric], n, seed)
    low, high = np.quantile(draws, [0.025, 0.975]) if draws else (value, value)
    return QualityInterval(value, float(low), float(high), len(units))


@dataclass
class Comparison:
    model: str
    units: int
    model_quality: float
    jev_quality: float
    diff: float
    low95: float
    high95: float
    low90: float
    high90: float
    mdd: float
    verdict: str
    # Two-sided bootstrap p-value for a non-zero difference (Holm-adjusted in the report).
    p_value: float = 1.0


def verdict(low95: float, high95: float, low90: float, high90: float, margin: float) -> str:
    if low95 > 0:
        return "model better"
    if high95 < 0:
        return "Jev better"
    if -margin < low90 and high90 < margin:
        return f"equivalent (±{margin:g})"
    return "inconclusive"


def compare_to_jev(role: str, rows: list[CallLog], jev_model: str, model: str, margin: float,
                   n: int = N_BOOTSTRAP, seed: int = 42) -> Comparison | None:
    """Model minus Jev on the units both were scored on, with invalid outputs counted as wrong."""
    jev_groups = _by_unit(role, penalise_invalid(role, [r for r in rows if r.model_requested == jev_model]))
    model_groups = _by_unit(role, penalise_invalid(role, [r for r in rows if r.model_requested == model]))
    units = sorted(set(jev_groups) & set(model_groups))
    if not units:
        return None
    jev_metric, model_metric = _metric(role, jev_model), _metric(role, model)
    jev_value = jev_metric([row for unit in units for row in jev_groups[unit]])
    model_value = model_metric([row for unit in units for row in model_groups[unit]])
    if jev_value is None or model_value is None:
        return None
    jev_draws, model_draws = _resample(role, units, [jev_groups, model_groups],
                                       [jev_metric, model_metric], n, seed)
    diffs = np.asarray(model_draws) - np.asarray(jev_draws)
    if len(diffs) == 0:
        return None
    low95, high95 = (float(x) for x in np.quantile(diffs, [0.025, 0.975]))
    low90, high90 = (float(x) for x in np.quantile(diffs, [0.05, 0.95]))
    # Smallest true difference detectable with 80% power at a two-sided 5% level.
    mdd = 2.8 * float(np.std(diffs))
    return Comparison(model, len(units), model_value, jev_value, model_value - jev_value,
                      low95, high95, low90, high90, mdd, verdict(low95, high95, low90, high90, margin),
                      bootstrap_p(diffs))


def bootstrap_p(diffs: np.ndarray) -> float:
    """Two-sided p-value for H0: difference = 0, from the bootstrap standard error (Wald).

    A percentile p-value is floored at 1/n (0.001 with 1000 draws), which makes Holm over
    ~58 comparisons unable to go below 0.058; the normal approximation has no floor.
    """
    from math import erfc, sqrt

    diffs = np.asarray(diffs, dtype=float)
    se = float(np.std(diffs, ddof=1))
    if se == 0.0:
        return 1.0 if float(np.mean(diffs)) == 0.0 else 0.0
    z = float(np.mean(diffs)) / se
    return float(erfc(abs(z) / sqrt(2)))


def holm(p_values: list[float]) -> list[float]:
    """Holm step-down adjusted p-values, in the input order."""
    order = sorted(range(len(p_values)), key=lambda i: p_values[i])
    adjusted = [0.0] * len(p_values)
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, min(1.0, (len(p_values) - rank) * p_values[index]))
        adjusted[index] = running
    return adjusted
