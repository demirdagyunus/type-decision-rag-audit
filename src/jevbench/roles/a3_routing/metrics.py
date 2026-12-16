"""A3 metrics: classification quality, calibration, and option-order flip rate."""

from collections import defaultdict
from dataclasses import dataclass

from jevbench.logging.schema import CallLog
from jevbench.metrics.calibration import Calibration, calibration
from jevbench.metrics.classification import BinaryScores, binary_scores, multiclass_scores


@dataclass
class A3aResult:
    model: str
    scores: BinaryScores
    calibration: Calibration


@dataclass
class A3bResult:
    model: str
    accuracy: float
    macro_f1: float
    flip_rate: float


def score_retrieval(rows: list[CallLog], threshold: float = 0.5) -> list[A3aResult]:
    grouped: dict[str, list[CallLog]] = defaultdict(list)
    for row in rows:
        if not row.warmup and row.valid_output and row.meta.get("positive_prob") is not None:
            grouped[row.model_requested].append(row)
    results = []
    for model, group in sorted(grouped.items()):
        gold = [bool(row.gold_label) for row in group]
        probs = [float(row.meta["positive_prob"]) for row in group]
        results.append(A3aResult(
            model=model,
            scores=binary_scores(gold, [prob >= threshold for prob in probs]),
            calibration=calibration(probs, gold),
        ))
    return results


def score_query_type(rows: list[CallLog], labels: list[str]) -> list[A3bResult]:
    grouped: dict[str, list[CallLog]] = defaultdict(list)
    for row in rows:
        if not row.warmup and row.valid_output:
            grouped[row.model_requested].append(row)

    results = []
    for model, group in sorted(grouped.items()):
        by_base: dict[str, list[CallLog]] = defaultdict(list)
        for row in group:
            by_base[row.meta.get("base_id", row.example_id)].append(row)
        reference = [rows_[0] for rows_ in by_base.values()]
        scores = multiclass_scores(
            [str(row.gold_label) for row in reference],
            [str(row.decision) for row in reference],
            labels,
        )
        flipped = sum(
            len({row.decision for row in rows_}) > 1 for rows_ in by_base.values() if len(rows_) > 1
        )
        compared = sum(len(rows_) > 1 for rows_ in by_base.values())
        results.append(A3bResult(
            model=model,
            accuracy=scores["accuracy"],
            macro_f1=scores["macro_f1"],
            flip_rate=flipped / compared if compared else 0.0,
        ))
    return results
