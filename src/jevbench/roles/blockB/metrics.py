"""Block B metrics, computed from the call logs alone.

Quality reuses each role's own scorer. Calibration, selective prediction, consistency,
wording sensitivity, format reliability, latency and cost are computed here because
they are compared across roles.
"""

from collections import defaultdict
from dataclasses import dataclass, field

import numpy as np

from jevbench.logging.schema import CallLog
from jevbench.metrics.calibration import Calibration, calibration
from jevbench.metrics.selective import aurc, coverage_at_risk, coverage_risk
from jevbench.roles.a1_rerank.metrics import score as score_rerank
from jevbench.roles.a2_filter.metrics import score as score_filter
from jevbench.roles.a3_routing.metrics import score_query_type, score_retrieval
from jevbench.roles.a4_abstention.metrics import score as score_abstention
from jevbench.roles.a5_groundedness.metrics import score as score_groundedness

QUALITY_NAME = {
    "a1_rerank": "ndcg@10",
    "a2_filter": "f1",
    "a3a": "f1",
    "a3b": "macro_f1",
    "a4_abstention": "auroc",
    "a5_groundedness": "f1",
}


@dataclass
class Quality:
    name: str
    value: float
    per_example: dict[str, float] = field(default_factory=dict)


def quality_of(role: str, rows: list[CallLog]) -> dict[str, Quality]:
    """Primary quality metric per model, plus a per-example breakdown for paired tests."""
    if role == "a1_rerank":
        return {r.model: Quality("ndcg@10", r.ranking.get("ndcg@10", 0.0)) for r in score_rerank(rows)}
    if role == "a2_filter":
        return {r.model: Quality("f1", r.scores.f1) for r in score_filter(rows) if r.threshold == 0.5}
    if role == "a3a":
        return {r.model: Quality("f1", r.scores.f1) for r in score_retrieval(rows)}
    if role == "a3b":
        return {r.model: Quality("macro_f1", r.macro_f1) for r in score_query_type(rows, ["simple", "multi_hop"])}
    if role == "a4_abstention":
        return {r.model: Quality("auroc", r.calibration.auroc or 0.0) for r in score_abstention(rows)}
    if role == "a5_groundedness":
        return {r.model: Quality("f1", r.claim_level.f1) for r in score_groundedness(rows)}
    raise ValueError(f"unknown role {role!r}")


def correctness(row: CallLog) -> bool | None:
    """Whether the logged decision matches the gold label, for paired comparisons."""
    if not row.valid_output or row.gold_label is None or row.decision is None:
        return None
    if isinstance(row.gold_label, bool):
        return (row.decision == "true") == row.gold_label
    return str(row.decision) == str(row.gold_label)


def calibration_of(rows: list[CallLog]) -> Calibration | None:
    usable = [
        row for row in rows
        if row.meta.get("positive_prob") is not None and isinstance(row.gold_label, bool)
    ]
    if not usable:
        return None
    return calibration(
        [float(row.meta["positive_prob"]) for row in usable],
        [bool(row.gold_label) for row in usable],
    )


def selective_of(rows: list[CallLog], risk_target: float = 0.05) -> dict[str, float] | None:
    usable = []
    for row in rows:
        if row.probabilities and correctness(row) is not None:
            usable.append(row)
    if not usable:
        return None
    confidence = [max(row.probabilities.values()) for row in usable]  # type: ignore[union-attr]
    correct = [bool(correctness(row)) for row in usable]
    points = coverage_risk(confidence, correct)
    return {"aurc": aurc(points), "coverage_at_risk": coverage_at_risk(points, risk_target) or 0.0}


def consistency(rows: list[CallLog]) -> dict[str, float]:
    """Flip rate and mean probability std across repeats of the same item."""
    by_item: dict[str, list[CallLog]] = defaultdict(list)
    for row in rows:
        if row.valid_output and "repeat" in row.meta:
            by_item[row.example_id].append(row)
    compared = [group for group in by_item.values() if len(group) > 1]
    if not compared:
        return {"flip_rate": 0.0, "prob_std": 0.0, "items": 0}
    flipped = sum(len({row.decision for row in group}) > 1 for group in compared)
    spreads = []
    for group in compared:
        # The probability of the first repeat's decision, so a flip shows up as spread.
        reference = group[0].decision
        probs = [row.probabilities.get(reference, 0.0) for row in group if row.probabilities]
        if len(probs) > 1:
            spreads.append(float(np.std(probs)))
    return {
        "flip_rate": flipped / len(compared),
        "prob_std": float(np.mean(spreads)) if spreads else 0.0,
        "items": len(compared),
    }


def wording_sensitivity(rows: list[CallLog]) -> dict[str, float]:
    """Flip rate across paraphrases and across option-order permutations."""
    return {
        "paraphrase_flip_rate": _flip_rate(rows, "paraphrase"),
        "permutation_flip_rate": _flip_rate(rows, "permutation"),
    }


def _flip_rate(rows: list[CallLog], key: str) -> float:
    by_item: dict[str, list[CallLog]] = defaultdict(list)
    for row in rows:
        if row.valid_output and key in row.meta:
            by_item[row.example_id].append(row)
    compared = [group for group in by_item.values() if len({row.meta[key] for row in group}) > 1]
    if not compared:
        return 0.0
    flipped = sum(len({row.decision for row in group}) > 1 for group in compared)
    return flipped / len(compared)


def format_reliability(rows: list[CallLog]) -> dict[str, float]:
    if not rows:
        return {"invalid_rate": 0.0, "error_rate": 0.0}
    return {
        "invalid_rate": sum(not row.valid_output for row in rows) / len(rows),
        "error_rate": sum(bool(row.error_type) for row in rows) / len(rows),
    }


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(round(pct / 100 * (len(ordered) - 1))))]


def latency_of(rows: list[CallLog]) -> dict[str, float]:
    values = [row.latency_ms for row in rows if not row.cached and row.latency_ms > 0]
    return {f"p{pct}": _percentile(values, pct) for pct in (50, 95, 99)}


def cost_of(rows: list[CallLog]) -> dict[str, float]:
    decisions = [row for row in rows if row.valid_output]
    total = sum(row.cost_usd for row in rows)
    per_decision = total / len(decisions) if decisions else 0.0
    return {"per_decision": per_decision, "per_1k": per_decision * 1000, "total": total}
