from jevbench.analysis.blockC import _split_run_id, _with_compute
from jevbench.logging.schema import CallLog
from jevbench.roles.blockC.conditions import Condition
from jevbench.roles.blockC.cost import compute_usd
from jevbench.roles.blockC.evidence import FULL, Outcome, conditions, gold_variant, reinsertion


def test_run_ids_parse_for_original_and_expansion_prefixes():
    assert _split_run_id("c_P2-small-20261020-1") == ("P2", "small")
    assert _split_run_id("cx_2wiki_P6-routed-20261020-1", "cx_2wiki_") == ("P6", "routed")
    assert _split_run_id("cx_calib-2wiki-dev-20261020", "cx_2wiki_") is None


def test_compute_is_backfilled_from_local_rows():
    local = CallLog(run_id="r", role="rerank", example_id="q", dataset="d", model_requested="bge",
                    prob_method="local", latency_ms=120.0)
    trace = CallLog(run_id="r", role="trace", example_id="q", dataset="d", model_requested="g")
    (out,) = _with_compute([local, trace])
    assert out.meta["compute_ms"] == 120.0


def test_compute_usd_prices_wall_time():
    assert compute_usd(3_600_000, 1.0) == 1.0


def test_condition_grid_skips_prompt_when_unfiltered():
    grid = conditions({"top_k": [5, 10], "filter": [None, 0.3], "prompts": ["standard", "bridge"]})
    names = {c.name for c in grid}
    assert names == {"k5-fnone", "k10-fnone", "k5-f0.3-standard", "k5-f0.3-bridge",
                     "k10-f0.3-standard", "k10-f0.3-bridge"}


def _outcome(question: str, condition: Condition, em: float, all_gold: bool) -> Outcome:
    return Outcome(question, condition.name, "small", em, em, all_gold, 1.0 if all_gold else 0.5, 100, 0.9)


def test_reinsertion_attributes_the_gap_to_lost_gold():
    base = Condition(5, None, "standard")
    outcomes = []
    for i in range(10):
        lost = i < 4
        outcomes.append(_outcome(f"q{i}", FULL, 1.0, True))
        outcomes.append(_outcome(f"q{i}", base, 0.0 if lost else 1.0, not lost))
        outcomes.append(_outcome(f"q{i}", gold_variant(base), 1.0, True))
    result = reinsertion(outcomes, base, "small", threshold=0.4)
    assert result is not None
    assert result.lost_gold == 4
    assert result.delta_lost == 1.0
    assert result.explained_share == 1.0
