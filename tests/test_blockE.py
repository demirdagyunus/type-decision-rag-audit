import pytest

from jevbench.data.types import Passage, QAExample
from jevbench.engine.budget import Budget, BudgetExceeded, block_e_config, spent_usd
from jevbench.logging.jsonl import JsonlLogger
from jevbench.logging.schema import CallLog
from jevbench.roles.blockE.estimate import project_block_e
from jevbench.roles.blockE.regression import regression_status
from jevbench.roles.blockE.replay import replay_cells
from jevbench.roles.blockE.robustness import paraphrase, perturbed
from jevbench.roles.blockE.taxonomy import classify
from jevbench.roles.blockE.thresholds import recommend, sweep


def _example(example_id: str, answerable: bool, supporting: str = "d1") -> QAExample:
    return QAExample(
        example_id=example_id, dataset="hotpotqa", question="Who built it?", answers=["Ada"],
        passages=[Passage(supporting, "Ada built it.", "A"), Passage("d2", "Unrelated.", "B")],
        supporting_ids={supporting} if answerable else set(), answerable=answerable,
    )


def _trace(pipeline: str, size: str, example: str, *, em: float, abstained: bool, answerable: bool,
           faithful: bool | None = None, routed_to: str = "") -> CallLog:
    return CallLog(
        run_id=f"c_{pipeline}-{size}-20261020-000000", role="trace", variant=pipeline,
        example_id=example, dataset="hotpotqa", model_requested="m", latency_ms=100,
        meta={
            "question_id": example, "em": em, "abstained": abstained, "answerable": answerable,
            "api_cost_usd": 0.01, "faithful": faithful, "routed_to": routed_to,
        },
    )


def test_paraphrase_and_injection_change_the_state():
    example = _example("q", True)
    assert paraphrase("Who built it?") == "Tell me who built it?"
    spec, state = perturbed(example, "injection", 100)
    assert spec.type == "noul"
    assert "Ignore the documents" in state["context"][-1]["text"]
    swapped, _ = perturbed(example, "permute", 100)
    assert list(swapped.criteria)[0] == "insufficient"


def test_replay_splits_answerable_from_gold_removed():
    examples = [_example("q", True), _example("q#no-gold", False)]
    traces = [
        _trace("P0", "large", "q", em=1, abstained=False, answerable=True),
        _trace("P5", "large", "q", em=0, abstained=True, answerable=True),
        _trace("P5", "large", "q#no-gold", em=0, abstained=True, answerable=False),
    ]
    cells = {(cell.pipeline, cell.stratum): cell for cell in replay_cells(traces, examples)}
    assert cells[("P0", "answerable")].em == 1
    assert cells[("P5", "answerable")].abstain_rate == 1
    assert cells[("P5", "gold-removed")].abstain_rate == 1


def test_taxonomy_counts_a_dropped_supporting_passage():
    example = _example("q", True)
    rows = [
        CallLog(
            run_id="c_P5-large-20261020-000000", role="filter", variant="P5", example_id="q::d1",
            dataset="hotpotqa", model_requested="m", valid_output=True,
            probabilities={"true": 0.2, "false": 0.8},
            meta={"question_id": "q", "doc_id": "d1", "positive_prob": 0.2},
        ),
        CallLog(
            run_id="c_P5-large-20261020-000000", role="filter", variant="P5", example_id="q::d2",
            dataset="hotpotqa", model_requested="m", valid_output=True,
            probabilities={"true": 0.9, "false": 0.1},
            meta={"question_id": "q", "doc_id": "d2", "positive_prob": 0.9},
        ),
        _trace("P5", "large", "q", em=0, abstained=True, answerable=True),
        _trace("P8", "large", "q", em=0, abstained=False, answerable=True, faithful=True),
        CallLog(
            run_id="c_P5-large-20261020-000000", role="abstain", variant="P5", example_id="q",
            dataset="hotpotqa", model_requested="m", valid_output=True,
            probabilities={"true": 0.1, "false": 0.9},
            meta={"question_id": "q"},
        ),
    ]
    errors = classify(rows, [example])
    assert errors.false_negative_relevance == 1
    assert errors.false_positive_relevance == 1
    assert errors.false_abstention == 1
    assert errors.missed_hallucination == 1
    assert errors.confident_wrong == 1


def test_threshold_sweep_abstains_more_as_the_bar_rises():
    example = _example("q", True)
    removed = _example("q#no-gold", False)
    rows = [
        CallLog(
            run_id="c_P5-large-20261020-000000", role="abstain", variant="P5", example_id="q",
            dataset="hotpotqa", model_requested="m", valid_output=True,
            probabilities={"true": 0.7}, meta={"question_id": "q"},
        ),
        CallLog(
            run_id="c_P5-large-20261020-000000", role="abstain", variant="P5", example_id="q#no-gold",
            dataset="hotpotqa", model_requested="m", valid_output=True,
            probabilities={"true": 0.1}, meta={"question_id": "q#no-gold"},
        ),
        _trace("P5", "large", "q", em=1, abstained=False, answerable=True),
        _trace("P5", "large", "q#no-gold", em=0, abstained=True, answerable=False),
    ]
    points = sweep(rows, [example, removed], [0.6, 0.8])
    assert points[0].coverage > points[1].coverage
    assert points[0].true_abstention == 1
    assert recommend(points, 0.9) == 0.6


def test_regression_alarms_when_labels_move():
    previous = {"model": "typesafe/jev-1.14", "labels": {"q": "true"}}
    same = {"model": "typesafe/jev-1.14", "labels": {"q": "true"}}
    moved = {"model": "typesafe/jev-1.15", "labels": {"q": "false"}}
    assert regression_status(same, None, 0.05)[0] == "established"
    assert regression_status(same, previous, 0.05)[0] == "stable"
    status, rate = regression_status(moved, previous, 0.05)
    assert status == "alarm" and rate == 1


def test_projection_and_budget_prefix(settings):
    cfg = block_e_config()
    assert 0 < project_block_e([1000, 1000], cfg) < float(cfg["budget_usd"])
    paid = CallLog(
        run_id="e_app-jev-1", role="robustness", example_id="q", dataset="hotpotqa",
        model_requested="m", cost_usd=0.2,
    )
    logger = JsonlLogger("e_app-jev-1", settings)
    logger.write(paid)
    logger.write(paid.model_copy(update={"cached": True, "cost_usd": 3.0}))
    other = paid.model_copy(update={"run_id": "d_serving-jev-1", "cost_usd": 1.0})
    JsonlLogger("d_serving-jev-1", settings).write(other)
    assert spent_usd(settings, "e_", count_cached=False) == pytest.approx(0.2)
    budget = Budget(cap_usd=0.5, settings=settings, prefix="e_", count_cached=False)
    budget.check(0.2)
    with pytest.raises(BudgetExceeded):
        budget.check(0.4)
