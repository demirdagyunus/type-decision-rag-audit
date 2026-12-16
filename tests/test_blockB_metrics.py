from jevbench.engine.budget import exceeds_projection
from jevbench.engine.types import DecisionItem
from jevbench.logging.schema import CallLog
from jevbench.roles.blockB.metrics import consistency, cost_of, wording_sensitivity
from jevbench.roles.blockB.subset import _take


def _row(example: str, decision: str, **meta) -> CallLog:
    probabilities = {"true": 0.8, "false": 0.2} if decision == "true" else {"true": 0.2, "false": 0.8}
    return CallLog(
        run_id="r", role="a3a", example_id=example, dataset="d", model_requested="m",
        valid_output=True, decision=decision, probabilities=probabilities, gold_label=True,
        cost_usd=0.01, meta=meta,
    )


def test_consistency_counts_flips_and_probability_spread():
    rows = [
        _row("a", "true", repeat=0), _row("a", "true", repeat=1),
        _row("b", "true", repeat=0), _row("b", "false", repeat=1),
    ]
    result = consistency(rows)
    assert result["flip_rate"] == 0.5
    assert result["prob_std"] > 0
    assert result["items"] == 2


def test_wording_flip_rate_ignores_identical_decisions():
    rows = [
        _row("a", "true", paraphrase="p1"), _row("a", "true", paraphrase="p2"),
        _row("b", "true", paraphrase="p1"), _row("b", "false", paraphrase="p2"),
    ]
    assert wording_sensitivity(rows)["paraphrase_flip_rate"] == 0.5


def test_cost_per_thousand_decisions():
    rows = [_row(str(i), "true") for i in range(4)]
    assert cost_of(rows)["per_1k"] == 10.0


def test_a_one_cent_estimate_gap_is_not_an_overrun():
    assert not exceeds_projection(0.0086, 0.0078)
    assert exceeds_projection(0.20, 0.07)


def test_fraction_slice_is_nested_in_the_full_subset():
    items = [DecisionItem(example_id=str(i), dataset="d", state={}, gold=None) for i in range(100)]
    full = _take(items, 100, seed=42)
    quarter = _take(full, 25, seed=42)
    tenth = _take(full, 10, seed=42)
    assert {item.example_id for item in tenth} <= {item.example_id for item in full}
    assert {item.example_id for item in quarter} <= {item.example_id for item in full}
    assert len(quarter) == 25
