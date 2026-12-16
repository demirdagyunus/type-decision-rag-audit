import pytest

from jevbench.metrics.agreement import cohens_kappa, spearman
from jevbench.metrics.bootstrap import bootstrap_ci, mcnemar, paired_difference_ci
from jevbench.metrics.calibration import calibration
from jevbench.metrics.classification import binary_scores, multiclass_scores
from jevbench.metrics.ranking import ranking_metrics
from jevbench.metrics.selective import aurc, coverage_at_risk, coverage_risk


def test_ranking_perfect_order_scores_one():
    qrels = {"q1": {"a": 2, "b": 1}}
    run = {"q1": {"a": 0.9, "b": 0.5, "c": 0.1}}
    scores = ranking_metrics(qrels, run, ks=(10,))
    assert scores["ndcg@10"] == pytest.approx(1.0)
    assert scores["mrr@10"] == pytest.approx(1.0)
    assert scores["recall@10"] == pytest.approx(1.0)


def test_ranking_reversed_order_is_worse():
    qrels = {"q1": {"a": 1}}
    good = ranking_metrics(qrels, {"q1": {"a": 1.0, "b": 0.1}}, ks=(10,))
    bad = ranking_metrics(qrels, {"q1": {"b": 1.0, "a": 0.1}}, ks=(10,))
    assert good["mrr@10"] > bad["mrr@10"]


def test_ranking_ignores_queries_with_no_relevant_document():
    qrels = {"q1": {"a": 1}}
    run = {"q1": {"a": 1.0}, "q2": {"b": 0.4, "c": 0.1}}
    scores = ranking_metrics(qrels, run, ks=(10,))
    assert scores["ndcg@10"] == pytest.approx(1.0)


def test_binary_scores():
    scores = binary_scores([True, True, False, False], [True, False, False, True])
    assert scores.precision == pytest.approx(0.5)
    assert scores.recall == pytest.approx(0.5)
    assert scores.support_positive == 2


def test_multiclass_perfect():
    scores = multiclass_scores(["a", "b", "a"], ["a", "b", "a"], ["a", "b"])
    assert scores["accuracy"] == 1.0
    assert scores["macro_f1"] == 1.0


def test_calibration_perfect_predictions():
    result = calibration([0.01, 0.02, 0.98, 0.99], [False, False, True, True])
    assert result.ece < 0.05
    assert result.brier < 0.01
    assert result.auroc == pytest.approx(1.0)


def test_calibration_overconfident_has_high_ece():
    result = calibration([0.99] * 10, [False] * 10)
    assert result.ece > 0.9


def test_coverage_risk_high_threshold_shrinks_coverage():
    points = coverage_risk([0.9, 0.6, 0.4], [True, False, True], thresholds=[0.0, 0.5, 0.8])
    assert points[0].coverage == pytest.approx(1.0)
    assert points[-1].coverage < points[0].coverage
    assert aurc(points) >= 0.0


def test_coverage_at_risk_finds_safe_operating_point():
    points = coverage_risk([0.95, 0.9, 0.55], [True, True, False], thresholds=[0.5, 0.8])
    assert coverage_at_risk(points, risk_target=0.0) == pytest.approx(points[1].coverage)


def test_spearman_and_kappa():
    assert spearman([1, 2, 3, 4], [1, 2, 3, 5]) == pytest.approx(1.0)
    assert spearman([1], [1]) is None
    assert cohens_kappa([1, 0, 1, 0], [1, 0, 1, 0]) == pytest.approx(1.0)


def test_bootstrap_interval_contains_mean():
    interval = bootstrap_ci([1.0] * 50 + [3.0] * 50, n=200)
    assert interval.low <= interval.mean <= interval.high
    assert interval.mean == pytest.approx(2.0)


def test_paired_difference_detects_shift():
    interval = paired_difference_ci([2.0] * 30, [1.0] * 30, n=200)
    assert interval.low > 0


def test_mcnemar_counts_disagreements():
    result = mcnemar([True, True, False, False], [True, False, False, True])
    assert result["only_a"] == 1
    assert result["only_b"] == 1
    # Balanced disagreements (1 vs 1) give the continuity-corrected statistic 0.5.
    assert result["statistic"] == pytest.approx(0.5)
