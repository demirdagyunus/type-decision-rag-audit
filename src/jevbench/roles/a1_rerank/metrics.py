"""A1 metrics from the call log: NDCG, MRR, Recall, plus latency and cost per query."""

from collections import defaultdict
from dataclasses import dataclass, field

from jevbench.logging.schema import CallLog
from jevbench.metrics.ranking import ranking_metrics


@dataclass
class A1Result:
    model: str
    retriever: str
    ranking: dict[str, float]
    queries: int
    latency_ms_per_query_p50: float
    cost_usd_per_query: float
    valid_rate: float
    per_query: dict[str, dict[str, float]] = field(default_factory=dict)


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, int(round(pct / 100 * (len(ordered) - 1))))
    return ordered[index]


def score(rows: list[CallLog]) -> list[A1Result]:
    grouped: dict[tuple[str, str], list[CallLog]] = defaultdict(list)
    for row in rows:
        if row.warmup or not row.valid_output:
            continue
        grouped[(row.model_requested, row.meta.get("retriever", ""))].append(row)

    results = []
    for (model, retriever), group in sorted(grouped.items()):
        qrels: dict[str, dict[str, int]] = defaultdict(dict)
        run: dict[str, dict[str, float]] = defaultdict(dict)
        latency: dict[str, float] = defaultdict(float)
        cost: dict[str, float] = defaultdict(float)
        for row in group:
            query_id = row.meta["query_id"]
            grade = int(row.gold_label or 0)
            if grade > 0:
                qrels[query_id][row.meta["doc_id"]] = grade
            run[query_id][row.meta["doc_id"]] = float(row.meta.get("score") or 0.0)
            latency[query_id] += row.latency_ms
            cost[query_id] += row.cost_usd
        results.append(
            A1Result(
                model=model,
                retriever=retriever,
                ranking=ranking_metrics(dict(qrels), dict(run)),
                queries=len(run),
                latency_ms_per_query_p50=_percentile(list(latency.values()), 50),
                cost_usd_per_query=sum(cost.values()) / len(cost) if cost else 0.0,
                valid_rate=1.0,
                per_query=dict(run),
            )
        )
    return results
