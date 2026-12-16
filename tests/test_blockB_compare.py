from jevbench.logging.schema import CallLog
from jevbench.roles.blockB.compare import compare_to_jev, penalise_invalid, quality_interval, verdict

JEV = "typesafe/jev-1.14"


def _row(model: str, index: int, gold: bool, prob: float | None, valid: bool = True) -> CallLog:
    decision = None if prob is None else ("true" if prob >= 0.5 else "false")
    return CallLog(
        run_id="b_a3a-test-x", test_block="B", role="a3a", example_id=f"q{index}", dataset="nq",
        model_requested=model, decision=decision, valid_output=valid, gold_label=gold,
        probabilities=None if prob is None else {"true": prob, "false": 1 - prob},
        meta={"positive_prob": prob},
    )


def test_invalid_output_counts_as_wrong():
    rows = [_row("m", 0, True, None, valid=False), _row("m", 1, False, 0.2)]
    fixed = penalise_invalid("a3a", rows)
    assert fixed[0].valid_output and fixed[0].decision == "false" and fixed[0].meta["positive_prob"] == 0.0
    assert fixed[1] is rows[1]


def test_dropping_invalid_would_inflate_quality():
    rows = [_row("m", i, True, 0.9) for i in range(20)] + [_row("m", 20 + i, True, None, False) for i in range(20)]
    rows += [_row("m", 40 + i, False, 0.1) for i in range(20)]
    interval = quality_interval("a3a", rows, "m", n=50)
    assert interval is not None and interval.units == 60
    assert interval.value < 0.9


def test_verdict_separates_equivalence_from_no_difference():
    assert verdict(0.01, 0.05, 0.02, 0.04, 0.05) == "model better"
    assert verdict(-0.05, -0.01, -0.04, -0.02, 0.05) == "Jev better"
    assert verdict(-0.03, 0.03, -0.02, 0.02, 0.05).startswith("equivalent")
    assert verdict(-0.2, 0.2, -0.15, 0.15, 0.05) == "inconclusive"


def test_identical_models_are_equivalent_on_shared_units():
    rows = []
    for i in range(200):
        gold = i % 2 == 0
        prob = 0.8 if (gold if i % 10 else not gold) else 0.2
        rows += [_row(JEV, i, gold, prob), _row("m", i, gold, prob)]
    result = compare_to_jev("a3a", rows, JEV, "m", margin=0.05, n=100)
    assert result is not None
    assert result.diff == 0.0 and result.verdict.startswith("equivalent")
