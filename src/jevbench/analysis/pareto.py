"""Cost-quality and latency-quality points for the Block B Pareto charts.

Each point is one (role, model) pair. Quality is the role's primary metric, passed in by
the caller so this stays agnostic of which metric a role optimises.
"""

from dataclasses import dataclass


@dataclass
class ParetoPoint:
    role: str
    model: str
    quality: float
    cost_usd_per_1k: float
    latency_p95_ms: float


def pareto_front(points: list[ParetoPoint]) -> list[ParetoPoint]:
    """Points not dominated on both quality (higher better) and cost (lower better)."""
    front = []
    for point in points:
        dominated = any(
            other.quality >= point.quality and other.cost_usd_per_1k <= point.cost_usd_per_1k
            and (other.quality > point.quality or other.cost_usd_per_1k < point.cost_usd_per_1k)
            for other in points
        )
        if not dominated:
            front.append(point)
    return sorted(front, key=lambda p: p.cost_usd_per_1k)
