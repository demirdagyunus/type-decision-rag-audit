from jevbench.analysis.a6 import compare
from jevbench.analysis.pareto import ParetoPoint, pareto_front
from jevbench.logging.schema import CallLog
from jevbench.roles.a6_judge.metrics import cost_ratio, score


def test_a6_agreement_and_cost_ratio():
    rows = [
        CallLog(run_id="r", role="a6", example_id=f"e{i}", dataset="d", model_requested="jev",
                prob_method="jev", valid_output=True, gold_label=grade, cost_usd=0.001,
                meta={"score": grade})
        for i, grade in enumerate([0, 1, 2, 3])
    ] + [
        CallLog(run_id="r", role="a6", example_id=f"f{i}", dataset="d", model_requested="frontier",
                prob_method="m2", valid_output=True, gold_label=grade, cost_usd=0.05,
                meta={"score": grade})
        for i, grade in enumerate([0, 1, 2, 3])
    ]
    results = {r.model: r for r in score(rows, task="relevance", binarise_at=2)}
    assert results["jev"].spearman == 1.0
    assert results["jev"].kappa == 1.0
    assert cost_ratio(results["jev"], results["frontier"]) == 0.02


def test_pareto_front_drops_dominated_points():
    points = [
        ParetoPoint("a1", "cheap-good", 0.8, 1.0, 100),
        ParetoPoint("a1", "expensive-worse", 0.7, 5.0, 200),
        ParetoPoint("a1", "expensive-better", 0.9, 5.0, 300),
    ]
    front = pareto_front(points)
    assert [p.model for p in front] == ["cheap-good", "expensive-better"]


def test_a6_comparison_pairs_items_and_counts_every_m2_sample():
    frontier = [
        CallLog(run_id="r", role="a6_judge", example_id=f"a{i}", dataset="ragtruth",
                model_requested="anthropic/claude-sonnet-5.5", valid_output=True, cost_usd=0.001,
                meta={"score": score_value, "hallucinated": hallucinated, "m2_cost_usd": 0.005})
        for i, (score_value, hallucinated) in enumerate([(3.0, False), (0.4, True), (2.6, False)])
    ]
    jev = [
        CallLog(run_id="j", role="a5", example_id=f"a{answer}#c{claim}", dataset="ragtruth",
                model_requested="typesafe/jev-1.14", valid_output=True, cost_usd=0.0001,
                meta={"answer_id": f"a{answer}", "positive_prob": prob})
        for answer, claim, prob in [(0, 0, 0.9), (0, 1, 0.8), (1, 0, 0.2), (2, 0, 0.7)]
    ]
    rows = {row.judge: row for row in compare("faithfulness", frontier, jev)}
    assert rows["anthropic/claude-sonnet-5.5"].cost_per_item == 0.005
    assert rows["anthropic/claude-sonnet-5.5"].auroc == 1.0
    assert rows["typesafe/jev-1.14"].auroc == 1.0
    assert rows["typesafe/jev-1.14"].cost_per_item == (0.0002 + 0.0001 + 0.0001) / 3
