"""End-to-end metrics for one Block C pipeline, read from its trace rows.

EM and token F1 use the same normalisation as the closed-book retrieval label.
Abstaining on an answerable question scores 0. Abstaining on a gold-removed
question is the correct decision and is reported separately, not as EM.
"""

from collections import Counter
from dataclasses import dataclass

from jevbench.logging.schema import CallLog
from jevbench.roles.a3_routing.closed_book import _normalise, exact_match
from jevbench.roles.blockC.cost import pipeline_total

EM_BAND = 0.02
DECISION_STAGES = ("rerank", "rerank_bridge", "filter", "abstain", "route")


def token_f1(prediction: str, answers: list[str]) -> float:
    predicted = _normalise(prediction).split()
    best = 0.0
    for answer in answers:
        gold = _normalise(answer).split()
        if not predicted and not gold:
            best = max(best, 1.0)
            continue
        if not predicted or not gold:
            continue
        overlap = sum((Counter(predicted) & Counter(gold)).values())
        if overlap == 0:
            continue
        precision = overlap / len(predicted)
        recall = overlap / len(gold)
        best = max(best, 2 * precision * recall / (precision + recall))
    return best


def score_answer(prediction: str, answers: list[str], *, answerable: bool, abstained: bool) -> tuple[float, float]:
    if not answerable or abstained:
        return 0.0, 0.0
    return (1.0 if exact_match(prediction, answers) else 0.0), token_f1(prediction, answers)


def token_reduction(pipeline_tokens: float, baseline_tokens: float) -> float:
    if baseline_tokens <= 0:
        return 0.0
    return (baseline_tokens - pipeline_tokens) / baseline_tokens


@dataclass
class PipelineSummary:
    pipeline: str
    generator: str
    queries: int
    answerable: int
    em: float
    f1: float
    cost_per_1k: float
    cost_per_correct: float | None
    false_abstention: float
    true_abstention: float
    faithful: float | None
    latency_p50: float
    latency_p95: float
    context_tokens: float
    decision_share: float
    routed_small_share: float | None
    routed_small_em: float | None
    routed_large_em: float | None
    api_cost: float
    jev_cost: float
    jev_input_tokens: int
    handoffs: int
    correct: int
    compute_ms: float = 0.0


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, int(round(pct / 100 * (len(ordered) - 1))))
    return ordered[index]


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def trace_api_cost(row: CallLog) -> float:
    """Stage rows hold the dollars. A trace repeats the query total in `api_cost_usd`."""
    if "api_cost_usd" in row.meta:
        return float(row.meta["api_cost_usd"])
    return row.cost_usd


def summarise(
    traces: list[CallLog],
    *,
    retrieval_per_query: float,
    human_usd: float,
    jev_price_per_m: float,
    jev_multiplier: float = 1.0,
) -> list[PipelineSummary]:
    groups: dict[tuple[str, str], list[CallLog]] = {}
    for row in traces:
        if row.role != "trace":
            continue
        key = (row.variant, str(row.meta.get("generator_size", "")))
        groups.setdefault(key, []).append(row)

    summaries = []
    for (pipeline, generator), rows in sorted(groups.items()):
        summaries.append(_one(
            pipeline, generator, rows, retrieval_per_query, human_usd, jev_price_per_m, jev_multiplier,
        ))
    return summaries


def _one(
    pipeline: str,
    generator: str,
    rows: list[CallLog],
    retrieval_per_query: float,
    human_usd: float,
    jev_price_per_m: float,
    jev_multiplier: float,
) -> PipelineSummary:
    answerable = [row for row in rows if row.meta.get("answerable")]
    unanswerable = [row for row in rows if not row.meta.get("answerable")]
    ems = [float(row.meta.get("em") or 0.0) for row in answerable]
    f1s = [float(row.meta.get("f1") or 0.0) for row in answerable]
    correct = sum(1 for value in ems if value == 1.0)
    false_abs = _mean([1.0 if row.meta.get("abstained") else 0.0 for row in answerable])
    true_abs = _mean([1.0 if row.meta.get("abstained") else 0.0 for row in unanswerable])
    judged = [row for row in rows if row.meta.get("faithful") is not None]
    faithful = _mean([1.0 if row.meta["faithful"] else 0.0 for row in judged]) if judged else None

    api = sum(trace_api_cost(row) for row in rows)
    jev_cost = sum(float(row.meta.get("jev_cost_usd") or 0.0) for row in rows)
    jev_tokens = sum(int(row.meta.get("jev_input_tokens") or 0) for row in rows)
    handoffs = sum(1 for row in rows if row.meta.get("abstained"))
    total = pipeline_total(
        api, len(rows), retrieval_per_query, handoffs, human_usd,
        jev_cost, jev_tokens, jev_price_per_m, jev_multiplier, list_price=jev_multiplier != 1.0,
    )
    decision = 0.0
    for row in rows:
        stage_cost = row.meta.get("stage_cost") or {}
        decision += sum(float(stage_cost.get(stage) or 0.0) for stage in DECISION_STAGES)
    operating = api + len(rows) * retrieval_per_query
    latencies = [row.latency_ms for row in rows]
    routed = [row for row in rows if row.meta.get("routed_to") in ("small", "large")]
    small = [row for row in routed if row.meta.get("routed_to") == "small" and row.meta.get("answerable")]
    large = [row for row in routed if row.meta.get("routed_to") == "large" and row.meta.get("answerable")]
    return PipelineSummary(
        pipeline=pipeline,
        generator=generator,
        queries=len(rows),
        answerable=len(answerable),
        em=_mean(ems),
        f1=_mean(f1s),
        cost_per_1k=(total / len(rows) * 1000) if rows else 0.0,
        cost_per_correct=(total / correct) if correct else None,
        false_abstention=false_abs,
        true_abstention=true_abs,
        faithful=faithful,
        latency_p50=_percentile(latencies, 50),
        latency_p95=_percentile(latencies, 95),
        context_tokens=_mean([float(row.meta.get("context_tokens") or 0.0) for row in rows]),
        decision_share=(decision / operating) if operating else 0.0,
        routed_small_share=(len([r for r in routed if r.meta.get("routed_to") == "small"]) / len(routed))
        if routed else None,
        routed_small_em=_mean([float(r.meta.get("em") or 0.0) for r in small]) if small else None,
        routed_large_em=_mean([float(r.meta.get("em") or 0.0) for r in large]) if large else None,
        api_cost=api,
        jev_cost=jev_cost,
        jev_input_tokens=jev_tokens,
        handoffs=handoffs,
        correct=correct,
        compute_ms=sum(float(row.meta.get("compute_ms") or 0.0) for row in rows),
    )


def quality_fixed_savings(summaries: list[PipelineSummary]) -> tuple[str | None, float | None]:
    """Cheapest pipeline within ±2 EM points of P1, and its saving against P1."""
    reference = next((row for row in summaries if row.pipeline == "P1"), None)
    if reference is None:
        return None, None
    band = [row for row in summaries if abs(row.em - reference.em) <= EM_BAND]
    if not band:
        return None, None
    cheapest = min(band, key=lambda row: (row.cost_per_1k, row.pipeline))
    if reference.cost_per_1k <= 0:
        return cheapest.pipeline, None
    return cheapest.pipeline, (reference.cost_per_1k - cheapest.cost_per_1k) / reference.cost_per_1k


def routing_quality_loss(routed: PipelineSummary | None, large_baseline: PipelineSummary | None) -> float | None:
    """How far the routing pipeline sits below the large generator's overall EM.

    Both sides include abstentions, so a query that never reached a generator is
    zero on each. Without a large run, the gap is between the queries P6 itself
    sent to each tier.
    """
    if routed is None:
        return None
    if large_baseline is not None:
        return large_baseline.em - routed.em
    if routed.routed_small_em is None or routed.routed_large_em is None:
        return None
    return routed.routed_large_em - routed.routed_small_em
