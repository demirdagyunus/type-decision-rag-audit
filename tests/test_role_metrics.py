from jevbench.logging.schema import CallLog
from jevbench.roles.a1_rerank.metrics import score as score_a1
from jevbench.roles.a3_routing.metrics import score_query_type, score_retrieval
from jevbench.roles.a4_abstention.metrics import score as score_a4
from jevbench.roles.a5_groundedness.metrics import score as score_a5


def _row(model, example_id, gold, prob, **meta):
    return CallLog(
        run_id="r", role="x", example_id=example_id, dataset=meta.pop("dataset", "d"),
        model_requested=model, decision="true" if prob >= 0.5 else "false",
        prob_method="jev", valid_output=True, gold_label=gold,
        meta={"positive_prob": prob, "score": prob, **meta},
    )


def test_a1_ranks_relevant_doc_first():
    rows = [
        CallLog(run_id="r", role="a1", example_id="q::a", dataset="scifact", model_requested="jev",
                prob_method="jev", valid_output=True, gold_label=2,
                meta={"query_id": "q", "doc_id": "a", "score": 0.9, "retriever": "bm25"}),
        CallLog(run_id="r", role="a1", example_id="q::b", dataset="scifact", model_requested="jev",
                prob_method="jev", valid_output=True, gold_label=0,
                meta={"query_id": "q", "doc_id": "b", "score": 0.1, "retriever": "bm25"}),
    ]
    result = score_a1(rows)[0]
    assert result.ranking["mrr@10"] == 1.0
    assert result.queries == 1


def test_a3a_separates_confident_decisions():
    rows = [
        _row("jev", "e1", True, 0.9),
        _row("jev", "e2", False, 0.1),
    ]
    result = score_retrieval(rows)[0]
    assert result.scores.f1 == 1.0
    assert result.calibration.auroc == 1.0


def test_a3b_flip_rate():
    rows = [
        CallLog(run_id="r", role="a3", example_id="q1#order0", dataset="d", model_requested="jev",
                decision="simple", prob_method="jev", valid_output=True, gold_label="simple",
                meta={"base_id": "q1", "order": 0}),
        CallLog(run_id="r", role="a3", example_id="q1#order1", dataset="d", model_requested="jev",
                decision="multi_hop", prob_method="jev", valid_output=True, gold_label="simple",
                meta={"base_id": "q1", "order": 1}),
    ]
    result = score_query_type(rows, ["simple", "multi_hop"])[0]
    assert result.flip_rate == 1.0
    assert result.accuracy == 1.0  # measured on the first order only


def test_a4_perfect_abstention_has_full_coverage_at_zero_risk():
    rows = [
        _row("jev", "e1", True, 0.95, dataset="squad_v2"),
        _row("jev", "e2", False, 0.05, dataset="squad_v2"),
    ]
    result = score_a4(rows, risk_target=0.0)[0]
    assert result.calibration.auroc == 1.0
    assert result.coverage_at_risk == 1.0


def test_a5_answer_level_flags_any_unsupported_claim():
    rows = [
        _row("jev", "a1#c0", True, 0.9, answer_id="a1", hallucinated_answer=True),
        _row("jev", "a1#c1", False, 0.1, answer_id="a1", hallucinated_answer=True),
        _row("jev", "a2#c0", True, 0.95, answer_id="a2", hallucinated_answer=False),
    ]
    result = score_a5(rows)[0]
    assert result.claim_level.recall == 1.0
    assert result.answer_level.f1 == 1.0
