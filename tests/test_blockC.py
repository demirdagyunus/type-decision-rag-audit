import pytest

from jevbench.data.types import Passage, QAExample
from jevbench.engine.budget import Budget, BudgetExceeded, block_c_config, spent_usd
from jevbench.logging.jsonl import JsonlLogger
from jevbench.logging.schema import CallLog
from jevbench.roles.a3_routing.closed_book import exact_match
from jevbench.roles.blockC.cost import component_cost, pipeline_total, reprice_jev
from jevbench.roles.blockC.estimate import project_plan
from jevbench.roles.blockC.metrics import (
    quality_fixed_savings,
    score_answer,
    summarise,
    token_f1,
    token_reduction,
)
from jevbench.roles.blockC.pipelines import PIPELINES


def test_exact_match_and_token_f1_share_the_closed_book_normalisation():
    assert exact_match("The Paris!", ["paris"])
    assert token_f1("paris france", ["paris"]) == pytest.approx(2 / 3)
    assert score_answer("paris", ["paris"], answerable=True, abstained=True) == (0.0, 0.0)
    assert score_answer("paris", ["paris"], answerable=False, abstained=False) == (0.0, 0.0)


def test_pipeline_matrix_matches_the_plan():
    assert [f"P{i}" for i in range(10)] + ["P3o", "P4o"] == list(PIPELINES)
    assert (PIPELINES["P3o"].reranker, PIPELINES["P3o"].filter, PIPELINES["P3o"].top_k) == ("open", "none", 5)
    p4o = PIPELINES["P4o"]
    assert (p4o.reranker, p4o.filter, p4o.abstain) == ("open", "open", "none")
    assert PIPELINES["P0"].reranker == "none" and PIPELINES["P0"].top_k == 10
    assert (PIPELINES["P1"].reranker, PIPELINES["P1"].top_k) == ("llm", 5)
    assert PIPELINES["P2"].reranker == "cross"
    assert PIPELINES["P3"].reranker == "jev" and PIPELINES["P3"].filter == "none"
    assert PIPELINES["P4"].filter == "jev" and PIPELINES["P4"].abstain == "none"
    assert PIPELINES["P5"].abstain == "jev" and PIPELINES["P5"].route is False
    assert PIPELINES["P6"].route is True
    assert PIPELINES["P7"].judge == "llm"
    assert PIPELINES["P8"].judge == "jev"
    assert (PIPELINES["P9"].reranker, PIPELINES["P9"].filter, PIPELINES["P9"].abstain, PIPELINES["P9"].judge) == (
        "llm", "llm", "llm", "none",
    )


def test_cost_model_charges_a_handoff_and_can_reprice_jev():
    kept = component_cost(0.0001, 0.01, 0.02, 0.005, False, 2.0)
    handed = component_cost(0.0001, 0.01, 0.0, 0.0, True, 2.0)
    assert kept == pytest.approx(0.0351)
    assert handed == pytest.approx(2.0101)
    assert reprice_jev(1.0, 0.2, 1_000_000, 0.042, 2) == pytest.approx(0.884)
    usage = pipeline_total(1.0, 1, 0.0, 0, 0.0, 0.2, 1_000_000, 0.042)
    doubled = pipeline_total(1.0, 1, 0.0, 0, 0.0, 0.2, 1_000_000, 0.042, multiplier=2, list_price=True)
    assert usage == 1.0
    assert doubled == pytest.approx(0.884)


def _trace(pipeline: str, example: str, **meta) -> CallLog:
    payload = {
        "answerable": True, "em": 0.0, "f1": 0.0, "abstained": False, "faithful": None,
        "context_tokens": 100, "generator_size": "small", "routed_to": "",
        "stage_cost": {"rerank": 0.0, "filter": 0.0, "abstain": 0.0, "route": 0.0},
        "api_cost_usd": 0.01, "jev_cost_usd": 0.0, "jev_input_tokens": 0,
    }
    payload.update(meta)
    return CallLog(
        run_id="c_test", role="trace", variant=pipeline, example_id=example, dataset="hotpotqa",
        model_requested="m", latency_ms=float(payload.get("latency_ms", 10)), meta=payload,
    )


def test_summary_counts_false_abstention_token_cut_and_cost_per_correct():
    traces = [
        _trace("P0", "a", em=1.0, f1=1.0, api_cost_usd=0.01, context_tokens=100),
        _trace("P0", "b", em=0.0, abstained=True, api_cost_usd=0.0, context_tokens=100),
        _trace("P0", "c", answerable=False, abstained=True, api_cost_usd=0.0, context_tokens=40),
        _trace("P1", "a", em=1.0, f1=1.0, api_cost_usd=0.02, context_tokens=80),
        _trace("P3", "a", em=1.0, f1=1.0, api_cost_usd=0.004, context_tokens=50),
    ]
    rows = {row.pipeline: row for row in summarise(
        traces, retrieval_per_query=0.0001, human_usd=2.0, jev_price_per_m=0.042,
    )}
    p0 = rows["P0"]
    assert p0.false_abstention == pytest.approx(0.5)
    assert p0.true_abstention == pytest.approx(1.0)
    assert p0.correct == 1
    assert p0.cost_per_correct == pytest.approx(4.0103)
    assert rows["P3"].context_tokens == 50
    assert token_reduction(50, 100) == pytest.approx(0.5)
    name, saving = quality_fixed_savings([rows["P0"], rows["P1"], rows["P3"]])
    assert name == "P3"
    assert saving is not None and saving > 0


def test_shared_rerank_is_charged_once_against_the_budget():
    example = QAExample(
        example_id="q1", dataset="hotpotqa", question="Who wrote it?", answers=["Ada"],
        passages=[Passage("d1", "word " * 40, "Title"), Passage("d2", "other " * 40, "Other")],
        supporting_ids={"d1"}, answerable=True,
    )
    estimate = project_plan([example], ["P3", "P5"], ["small"], block_c_config())
    assert estimate.new_spend_usd < estimate.attributed_usd
    assert {row.pipeline for row in estimate.rows} == {"P3", "P5"}


def test_block_c_budget_ignores_other_blocks_and_cached_rows(settings):
    paid = CallLog(
        run_id="c_P0-small-1", role="generate", example_id="q", dataset="hotpotqa",
        model_requested="m", cost_usd=1.5,
    )
    logger = JsonlLogger("c_P0-small-1", settings)
    logger.write(paid)
    logger.write(paid.model_copy(update={"cached": True, "cost_usd": 9.0}))
    JsonlLogger("b_a1-test-1", settings).write(paid.model_copy(update={"run_id": "b_a1-test-1", "cost_usd": 4.0}))
    assert spent_usd(settings, "c_", count_cached=False) == 1.5
    budget = Budget(cap_usd=2.0, settings=settings, prefix="c_", count_cached=False)
    budget.check(0.4)
    with pytest.raises(BudgetExceeded):
        budget.check(0.6)
