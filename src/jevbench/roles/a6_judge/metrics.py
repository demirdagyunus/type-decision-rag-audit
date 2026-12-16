"""A6 metrics: agreement with human labels and the cost ratio against the frontier judge."""

from collections import defaultdict
from dataclasses import dataclass

from jevbench.logging.schema import CallLog
from jevbench.metrics.agreement import cohens_kappa, spearman


@dataclass
class A6Result:
    task: str
    model: str
    spearman: float | None
    kappa: float | None
    cost_usd_per_item: float
    items: int


def score(rows: list[CallLog], task: str, binarise_at: float | None = None) -> list[A6Result]:
    grouped: dict[str, list[CallLog]] = defaultdict(list)
    for row in rows:
        if not row.warmup and row.valid_output and row.meta.get("score") is not None:
            grouped[row.model_requested].append(row)

    results = []
    for model, group in sorted(grouped.items()):
        scores = [float(row.meta["score"]) for row in group]
        grades = [float(row.gold_label) for row in group]
        kappa = None
        if binarise_at is not None:
            kappa = cohens_kappa(
                [int(grade >= binarise_at) for grade in grades],
                [int(score >= binarise_at) for score in scores],
            )
        results.append(A6Result(
            task=task,
            model=model,
            spearman=spearman(scores, grades),
            kappa=kappa,
            cost_usd_per_item=sum(row.cost_usd for row in group) / len(group),
            items=len(group),
        ))
    return results


def cost_ratio(jev: A6Result, frontier: A6Result) -> float | None:
    if not frontier.cost_usd_per_item:
        return None
    return jev.cost_usd_per_item / frontier.cost_usd_per_item
