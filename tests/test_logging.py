from jevbench.clients.base import CallResult
from jevbench.engine.run import log_decisions
from jevbench.engine.types import Decision, DecisionItem, QuestionSpec
from jevbench.logging.jsonl import JsonlLogger
from jevbench.roles.a2_filter.metrics import score as score_a2

SPEC = QuestionSpec("q", "noul", "is it?", {"true": "yes", "false": "no"})


def _decision(example_id, prob, gold, query_id, tokens, call_id):
    result = CallResult(ok=True, status=200, t_start=1.0, t_end=1.2,
                        body={"model": "typesafe/jev-1.14-x", "provider": "TypeSafe",
                              "usage": {"input_tokens": 100, "output_tokens": 5, "cost": 0.001}})
    result._identity = call_id  # noqa: SLF001 - tests share calls to check cost attribution
    decision = Decision(example_id=example_id, model="typesafe/jev-1.14", valid=True,
                        label="true" if prob >= 0.5 else "false", probabilities={"true": prob, "false": 1 - prob},
                        positive_prob=prob, prob_method="jev", call=result)
    item = DecisionItem(example_id=example_id, dataset="hotpotqa", state={}, gold=gold,
                        meta={"query_id": query_id, "doc_id": example_id, "tokens": tokens})
    return decision, item


def test_roundtrip_and_cost_attribution(settings):
    pairs = [
        _decision("q1::p1", 0.9, True, "q1", 100, "c1"),
        _decision("q1::p2", 0.2, False, "q1", 50, "c1"),
        _decision("q2::p1", 0.1, True, "q2", 80, "c2"),
    ]
    # Two decisions came from one fan-out call; cost must be counted once.
    pairs[1][0].call = pairs[0][0].call

    logger = JsonlLogger("run-1", settings)
    log_decisions([d for d, _ in pairs], [i for _, i in pairs], SPEC, logger, "a2_filter")

    rows = logger.read()
    assert len(rows) == 3
    assert rows[0].model_returned == "typesafe/jev-1.14-x"
    assert rows[0].provider_served == "TypeSafe"
    assert rows[0].cost_usd == 0.001
    assert rows[1].cost_usd == 0.0
    assert sum(row.cost_usd for row in rows) == 0.002

    results = score_a2(rows, thresholds=(0.5,))
    assert len(results) == 1
    assert results[0].scores.support_positive == 2
    assert results[0].gold_fully_kept_rate == 0.5
    assert results[0].token_reduction > 0


def test_failed_call_keeps_the_error_message(settings):
    result = CallResult(
        ok=False, status=400, error_type="http_400", error_message="reasoning.enabled is not supported",
    )
    decision = Decision(example_id="q", model="m", valid=False, call=result)
    item = DecisionItem(example_id="q", dataset="hotpotqa", state={}, gold=None)
    logger = JsonlLogger("run-err", settings)
    log_decisions([decision], [item], SPEC, logger, "a2_filter")
    assert logger.read()[0].error_message == "reasoning.enabled is not supported"


def test_retry_budget_is_bounded():
    from jevbench.clients.retry import RETRYABLE_STATUS

    assert 429 in RETRYABLE_STATUS and 529 in RETRYABLE_STATUS and 400 not in RETRYABLE_STATUS


def test_model_id_translation():
    from jevbench.clients.jev import model_for_backend

    assert model_for_backend("typesafe/jev-1.14", "openrouter") == "typesafe/jev-1.14"
    assert model_for_backend("typesafe/jev-1.14", "typesafe") == "jev-1.14"
    assert model_for_backend("~typesafe/jev-latest", "typesafe") == "jev-latest"
