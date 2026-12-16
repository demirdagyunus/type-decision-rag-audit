"""A4 metrics: AUROC, the coverage-risk curve, AURC, coverage at a fixed risk, ECE."""

from collections import defaultdict
from dataclasses import dataclass

from jevbench.logging.schema import CallLog
from jevbench.metrics.calibration import Calibration, calibration
from jevbench.metrics.selective import CoveragePoint, aurc, coverage_at_risk, coverage_risk


@dataclass
class A4Result:
    model: str
    dataset: str
    calibration: Calibration
    coverage_risk: list[CoveragePoint]
    aurc: float
    coverage_at_risk: float | None


def score(rows: list[CallLog], risk_target: float = 0.05) -> list[A4Result]:
    grouped: dict[tuple[str, str], list[CallLog]] = defaultdict(list)
    for row in rows:
        if not row.warmup and row.valid_output and row.meta.get("positive_prob") is not None:
            grouped[(row.model_requested, row.dataset)].append(row)

    results = []
    for (model, dataset), group in sorted(grouped.items()):
        # Gold is "answerable"; a decision is correct when it abstains exactly on the unanswerable ones.
        probs = [float(row.meta["positive_prob"]) for row in group]
        answerable = [bool(row.gold_label) for row in group]
        confidence = [max(prob, 1 - prob) for prob in probs]
        correct = [(prob >= 0.5) == label for prob, label in zip(probs, answerable)]
        points = coverage_risk(confidence, correct)
        results.append(A4Result(
            model=model,
            dataset=dataset,
            calibration=calibration(probs, answerable),
            coverage_risk=points,
            aurc=aurc(points),
            coverage_at_risk=coverage_at_risk(points, risk_target),
        ))
    return results
