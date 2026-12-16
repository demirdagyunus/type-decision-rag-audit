"""Selective prediction: coverage-risk curve, AURC, and coverage at a fixed risk.

A decision is emitted automatically when its confidence is at least the threshold.
Coverage is the share emitted; risk is the error rate among the emitted ones.
"""

from dataclasses import dataclass

import numpy as np


@dataclass
class CoveragePoint:
    threshold: float
    coverage: float
    risk: float


def coverage_risk(
    confidence: list[float],
    correct: list[bool],
    thresholds: list[float] | None = None,
) -> list[CoveragePoint]:
    conf = np.asarray(confidence, dtype=float)
    ok = np.asarray(correct, dtype=bool)
    if thresholds is None:
        thresholds = [float(value) for value in np.linspace(0.0, 1.0, 21)]
    points = []
    for threshold in thresholds:
        emitted = conf >= threshold
        count = int(emitted.sum())
        coverage = count / len(conf) if len(conf) else 0.0
        risk = float((~ok[emitted]).mean()) if count else 0.0
        points.append(CoveragePoint(threshold, coverage, risk))
    return points


def aurc(points: list[CoveragePoint]) -> float:
    """Area under the risk-coverage curve, integrated over coverage."""
    ordered = sorted(points, key=lambda point: point.coverage)
    area = 0.0
    for left, right in zip(ordered, ordered[1:]):
        area += (right.coverage - left.coverage) * (left.risk + right.risk) / 2
    return area


def coverage_at_risk(points: list[CoveragePoint], risk_target: float) -> float | None:
    """Highest coverage whose risk stays within the target, or None if none does."""
    eligible = [point.coverage for point in points if point.risk <= risk_target]
    return max(eligible) if eligible else None
