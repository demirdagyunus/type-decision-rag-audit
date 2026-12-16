"""Ranking metrics for reranking: NDCG@k, MRR@k, Recall@k, computed with ranx."""

from typing import Any

from ranx import Qrels, Run, evaluate


def ranking_metrics(
    qrels: dict[str, dict[str, int]],
    run: dict[str, dict[str, float]],
    ks: tuple[int, ...] = (5, 10),
) -> dict[str, float]:
    """`qrels` maps query id to {doc id: graded relevance}; `run` maps query id to {doc id: score}."""
    metrics = [f"ndcg@{k}" for k in ks] + [f"mrr@{k}" for k in ks] + [f"recall@{k}" for k in ks]
    if not qrels or not run:
        return {metric: 0.0 for metric in metrics}
    # A query whose top candidates are all non-relevant is in the run but not in
    # qrels. ranx refuses that mismatch unless told to drop those queries.
    scores: dict[str, Any] = evaluate(Qrels(qrels), Run(run), metrics=metrics, make_comparable=True)
    return {metric: float(scores[metric]) for metric in metrics}
