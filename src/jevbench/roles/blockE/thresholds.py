"""Sweep the abstention threshold. Higher thresholds only abstain more of what was generated."""

from dataclasses import dataclass

from jevbench.data.types import QAExample
from jevbench.logging.schema import CallLog
from jevbench.roles.blockE.replay import _size


@dataclass
class ThresholdPoint:
    threshold: float
    coverage: float
    em_when_covered: float
    true_abstention: float
    false_abstention: float


def sweep(
    rows: list[CallLog],
    examples: list[QAExample],
    thresholds: list[float],
) -> list[ThresholdPoint]:
    traces = {
        str(row.meta.get("question_id") or row.example_id): row
        for row in rows
        if row.role == "trace" and row.variant == "P5" and _size(row.run_id) == "large"
    }
    probabilities = {}
    for row in rows:
        if row.role != "abstain" or row.variant != "P5" or _size(row.run_id) != "large":
            continue
        if not row.probabilities or "true" not in row.probabilities:
            continue
        probabilities[str(row.meta.get("question_id") or row.example_id)] = float(row.probabilities["true"])

    points = []
    for threshold in thresholds:
        covered_em: list[float] = []
        answerable = 0
        false_abstain = 0
        removed = 0
        true_abstain = 0
        auto = 0
        for example in examples:
            probability = probabilities.get(example.example_id)
            if probability is None:
                continue
            kept = probability >= threshold
            if kept:
                auto += 1
            trace = traces.get(example.example_id)
            em = float(trace.meta.get("em") or 0.0) if trace is not None else 0.0
            if example.answerable:
                answerable += 1
                if kept:
                    covered_em.append(em)
                else:
                    false_abstain += 1
            else:
                removed += 1
                if not kept:
                    true_abstain += 1
        total = answerable + removed
        points.append(ThresholdPoint(
            threshold=threshold,
            coverage=auto / total if total else 0.0,
            em_when_covered=sum(covered_em) / len(covered_em) if covered_em else 0.0,
            true_abstention=true_abstain / removed if removed else 0.0,
            false_abstention=false_abstain / answerable if answerable else 0.0,
        ))
    return points


def recommend(points: list[ThresholdPoint], true_abstain_floor: float) -> float | None:
    """Lowest threshold that still catches the gold-removed floor. It abstains the least."""
    meeting = [point for point in points if point.true_abstention >= true_abstain_floor]
    if not meeting:
        return None
    return min(meeting, key=lambda point: point.threshold).threshold
