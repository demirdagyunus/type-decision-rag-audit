import httpx
import pytest

from jevbench.clients.openrouter_chat import error_body
from jevbench.engine.types import Decision
from jevbench.roles.blockC.calibrate import (
    DevQuestion,
    RoutePoint,
    RuleScore,
    best_route,
    best_rule,
    route_points,
    rule_scores,
)
from jevbench.roles.blockC.stages import combine_rerank_scores, large_probability, tier_for


def _decision(score=None, positive=None, valid=True, label=None, probabilities=None) -> Decision:
    return Decision(example_id="x", model="m", valid=valid, score=score, positive_prob=positive,
                    label=label, probabilities=probabilities)


def test_bridge_probability_lifts_a_low_relevance_passage_under_max_and_mean():
    relevance, bridge = _decision(score=0.6), _decision(positive=0.9)
    assert combine_rerank_scores(relevance, bridge, "relevance") == 0.6
    assert combine_rerank_scores(relevance, bridge, "max") == pytest.approx(0.9)
    assert combine_rerank_scores(relevance, bridge, "mean") == pytest.approx((0.2 + 0.9) / 2)
    assert combine_rerank_scores(relevance, _decision(valid=False), "max") == pytest.approx(0.2)
    assert combine_rerank_scores(_decision(valid=False), bridge, "max") == pytest.approx(0.9)
    with pytest.raises(ValueError):
        combine_rerank_scores(relevance, bridge, "sum")


def test_route_threshold_reads_p_large_and_fails_to_large():
    assert large_probability(_decision(probabilities={"simple": 0.8, "multi_hop": 0.2}), "multi_hop") == 0.2
    assert large_probability(_decision(label="large"), "large") == 1.0
    assert large_probability(_decision(valid=False), "large") is None
    assert tier_for(0.2, 0.15) == "large"
    assert tier_for(0.1, 0.15) == "small"
    assert tier_for(None, 0.15) == "large"


def test_rule_choice_prefers_complete_gold_then_the_cheaper_rule():
    ranked = {"q": [(0.9, True), (0.8, False), (0.1, True)]}
    assert rule_scores(ranked, 2, "relevance") == RuleScore("relevance", 0.5, 0.0)
    tie = [RuleScore("max", 0.9, 0.7), RuleScore("relevance", 0.9, 0.7)]
    assert best_rule(tie).rule == "relevance"
    assert best_rule([RuleScore("relevance", 0.9, 0.6), RuleScore("mean", 0.8, 0.7)]).rule == "mean"


def test_route_choice_takes_the_cheapest_point_within_the_em_band():
    questions = [
        DevQuestion("a", {"tier": 0.9}, em_small=0.0, em_large=1.0),
        DevQuestion("b", {"tier": 0.1}, em_small=1.0, em_large=1.0),
    ]
    points = {p.threshold: p for p in route_points(questions, "tier")}
    assert points[0.5].em == 1.0 and points[0.5].large_share == 0.5
    assert points[1.0].em == 0.5
    chosen = best_route(list(points.values()), large_em=1.0)
    assert chosen.large_share == 0.5
    fallback = best_route([RoutePoint("tier", 0.5, 0.4, 0.2), RoutePoint("tier", 0.1, 0.6, 0.9)], 1.0)
    assert fallback.em == 0.6


def test_error_body_surfaces_upstream_reason_and_empty_bodies():
    nested = httpx.Response(400, json={"error": {"message": "Provider returned error",
                                                 "metadata": {"raw": "temperature is not supported"}}})
    assert error_body(nested) == "Provider returned error | upstream: temperature is not supported"
    assert "empty body" in error_body(httpx.Response(400, content=b""))
    assert error_body(httpx.Response(404, text="not json")) == "not json"
