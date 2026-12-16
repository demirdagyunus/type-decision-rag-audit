import asyncio

import pytest

from jevbench.clients.base import CallResult
from jevbench.engine.budget import Budget, BudgetExceeded, block_d_config, spent_usd
from jevbench.logging.jsonl import JsonlLogger
from jevbench.logging.schema import CallLog
from jevbench.roles.blockD.estimate import project_block_d
from jevbench.roles.blockD.fallback import rank_or_keep
from jevbench.roles.blockD.metrics import (
    classify_error,
    gold_rank,
    latency_knee,
    message_parseable,
    percentile,
    server_latency_ms,
    spearman,
)
from jevbench.roles.blockD.payloads import questions_for, text_for_tokens


def test_percentile_knee_and_server_time():
    assert percentile([1, 2, 3, 4], 50) == 2
    assert latency_knee([(1, 100.0, 0.0), (8, 150.0, 0.0), (32, 250.0, 0.0)]) == 32
    result = CallResult(ok=True, status=200, headers={"server-timing": "total;dur=12.5"})
    assert server_latency_ms(result) == 12.5


def test_score_correlation_and_planted_rank():
    assert spearman([1, 2, 3], [1, 2, 3]) == pytest.approx(1)
    assert spearman([1, 2, 3], [3, 2, 1]) == pytest.approx(-1)
    assert gold_rank([0.1, 0.9, 0.2], 1) == 1
    assert gold_rank([0.9, 0.2, 0.3], 1) == 3


def test_payloads_hit_the_requested_size_and_primitive():
    text = text_for_tokens(100)
    assert 350 <= len(text) <= 450
    choice = questions_for("choice10", 1)
    assert len(choice["relevant"]["criteria"]) == 10
    assert len(questions_for("noul", 5)) == 5


def test_fallback_keeps_retrieval_order_when_scoring_fails():
    async def boom(_passages: list[str]) -> list[float]:
        raise RuntimeError("down")

    async def score(_passages: list[str]) -> list[float]:
        return [0.1, 0.9]

    kept, fell_back = asyncio.run(rank_or_keep(["a", "b"], boom))
    assert fell_back and kept == ["a", "b"]
    ordered, fell_back = asyncio.run(rank_or_keep(["a", "b"], score))
    assert fell_back is False and ordered == ["b", "a"]


def test_error_messages_are_classified():
    assert classify_error(400, "http_400", "maximum context length exceeded") == "context_limit"
    assert classify_error(0, "timeout", "") == "timeout"
    assert message_parseable(0, "timeout", "")
    assert message_parseable(400, "", "") is False


def test_projection_stays_under_the_cap():
    cfg = block_d_config()
    projected = project_block_d(cfg)
    assert 0 < projected < float(cfg["budget_usd"])


def test_block_d_budget_ignores_other_blocks(settings):
    paid = CallLog(
        run_id="d_serving-jev-1", role="d1", example_id="q", dataset="synthetic",
        model_requested="m", cost_usd=0.4,
    )
    logger = JsonlLogger("d_serving-jev-1", settings)
    logger.write(paid)
    logger.write(paid.model_copy(update={"cached": True, "cost_usd": 9.0}))
    other = paid.model_copy(update={"run_id": "c_P0-small-1", "cost_usd": 2.0})
    JsonlLogger("c_P0-small-1", settings).write(other)
    assert spent_usd(settings, "d_", count_cached=False) == 0.4
    budget = Budget(cap_usd=1.0, settings=settings, prefix="d_", count_cached=False)
    budget.check(0.5)
    with pytest.raises(BudgetExceeded):
        budget.check(0.7)
