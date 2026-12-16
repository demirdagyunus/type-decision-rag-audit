"""A5 metrics at claim level and at answer level.

An answer counts as hallucinated when any of its claims is judged unsupported, which
matches the RAGTruth response-level label.
"""

from collections import defaultdict
from dataclasses import dataclass

from jevbench.logging.schema import CallLog
from jevbench.metrics.calibration import Calibration, calibration
from jevbench.metrics.classification import BinaryScores, binary_scores


@dataclass
class A5Result:
    model: str
    threshold: float
    claim_level: BinaryScores
    answer_level: BinaryScores
    calibration: Calibration
    cost_usd_per_claim: float


def score(rows: list[CallLog], thresholds: tuple[float, ...] = (0.5,)) -> list[A5Result]:
    grouped: dict[str, list[CallLog]] = defaultdict(list)
    for row in rows:
        if not row.warmup and row.valid_output and row.meta.get("positive_prob") is not None:
            grouped[row.model_requested].append(row)

    results = []
    for model, group in sorted(grouped.items()):
        # Gold is "supported"; hallucination detection flips it.
        supported = [bool(row.gold_label) for row in group]
        probs = [float(row.meta["positive_prob"]) for row in group]
        calibrated = calibration(probs, supported)
        cost = sum(row.cost_usd for row in group) / len(group)
        for threshold in thresholds:
            predicted_supported = [prob >= threshold for prob in probs]
            results.append(A5Result(
                model=model,
                threshold=threshold,
                claim_level=binary_scores([not s for s in supported], [not p for p in predicted_supported]),
                answer_level=_answer_level(group, threshold),
                calibration=calibrated,
                cost_usd_per_claim=cost,
            ))
    return results


def _answer_level(rows: list[CallLog], threshold: float) -> BinaryScores:
    by_answer: dict[str, list[CallLog]] = defaultdict(list)
    for row in rows:
        by_answer[row.meta["answer_id"]].append(row)
    gold, predicted = [], []
    for group in by_answer.values():
        gold.append(bool(group[0].meta.get("hallucinated_answer")))
        predicted.append(any(float(row.meta["positive_prob"]) < threshold for row in group))
    return binary_scores(gold, predicted)
