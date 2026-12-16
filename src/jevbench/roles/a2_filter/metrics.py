"""A2 metrics: precision/recall of kept passages, token reduction, calibration."""

from collections import defaultdict
from dataclasses import dataclass

from jevbench.logging.schema import CallLog
from jevbench.metrics.calibration import Calibration, calibration
from jevbench.metrics.classification import BinaryScores, binary_scores

DEFAULT_THRESHOLDS = (0.3, 0.5, 0.7)


@dataclass
class A2Result:
    model: str
    threshold: float
    scores: BinaryScores
    gold_fully_kept_rate: float
    token_reduction: float
    calibration: Calibration


def score(rows: list[CallLog], thresholds: tuple[float, ...] = DEFAULT_THRESHOLDS) -> list[A2Result]:
    grouped: dict[str, list[CallLog]] = defaultdict(list)
    for row in rows:
        if not row.warmup and row.valid_output and row.meta.get("positive_prob") is not None:
            grouped[row.model_requested].append(row)

    results = []
    for model, group in sorted(grouped.items()):
        gold = [bool(row.gold_label) for row in group]
        probs = [float(row.meta["positive_prob"]) for row in group]
        calibrated = calibration(probs, gold)
        for threshold in thresholds:
            kept = [prob >= threshold for prob in probs]
            results.append(A2Result(
                model=model,
                threshold=threshold,
                scores=binary_scores(gold, kept),
                gold_fully_kept_rate=_gold_kept_rate(group, threshold),
                token_reduction=_token_reduction(group, threshold),
                calibration=calibrated,
            ))
    return results


def _gold_kept_rate(rows: list[CallLog], threshold: float) -> float:
    """Share of questions whose every supporting passage survives the threshold."""
    by_query: dict[str, list[CallLog]] = defaultdict(list)
    for row in rows:
        by_query[row.meta["query_id"]].append(row)
    kept = 0
    for group in by_query.values():
        gold_rows = [row for row in group if row.gold_label]
        if gold_rows and all(float(row.meta["positive_prob"]) >= threshold for row in gold_rows):
            kept += 1
    return kept / len(by_query) if by_query else 0.0


def _token_reduction(rows: list[CallLog], threshold: float) -> float:
    total = sum(int(row.meta.get("tokens", 0)) for row in rows)
    dropped = sum(int(row.meta.get("tokens", 0)) for row in rows
                  if float(row.meta["positive_prob"]) < threshold)
    return dropped / total if total else 0.0
