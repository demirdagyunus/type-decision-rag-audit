"""Tagged Block C reruns in the report, and the pre-registered filter threshold (filter_v2)."""

import json

import pytest

from jevbench.analysis.blockC import _split_run_id, apply_tag, load_traces, tag_parts, tagged_pipelines
from jevbench.logging.jsonl import JsonlLogger
from jevbench.logging.schema import CallLog
from jevbench.roles.blockC import filter_v2
from jevbench.roles.blockC.filter_v2 import (
    QuestionScores,
    choose,
    load_rule,
    question_scores,
    retention,
    write_prereg,
)

# --- run ids and tags -------------------------------------------------------------------------


def test_untagged_parse_skips_tagged_reruns():
    assert _split_run_id("c_P5-large-20261127-1") == ("P5", "large")
    assert _split_run_id("c_a13_P5-large-20261127-1") is None
    assert _split_run_id("cx_2wiki_a13_P6-routed-20261127-1", "cx_2wiki_") is None


def test_tagged_parse_reads_only_its_own_tag():
    assert _split_run_id("c_a13_P5-large-20261127-1", "c_", "a13") == ("P5", "large")
    assert _split_run_id("cx_2wiki_a13_P6-routed-1", "cx_2wiki_", "a13") == ("P6", "routed")
    assert _split_run_id("c_P5-large-20261127-1", "c_", "a13") is None
    assert _split_run_id("c_a13f14_P5-large-1", "c_", "a13") is None
    assert _split_run_id("c_a13f14_P5-large-1", "c_", "a13f14") == ("P5", "large")


def test_tag_parts():
    assert tag_parts("a13") == ["a13"]
    assert tag_parts("f14") == ["f14"]
    assert tag_parts("a13f14") == ["a13", "f14"]
    with pytest.raises(ValueError):
        tag_parts("a13x")


def _trace_run(settings, run_id: str, pipeline: str, em: float) -> None:
    logger = JsonlLogger(run_id, settings)
    logger.write(CallLog(run_id=run_id, test_block="C", role="trace", variant=pipeline, example_id="q1",
                         dataset="hotpotqa", model_requested="g",
                         meta={"answerable": True, "em": em, "generator_size": "large"}))


def test_load_traces_with_tag_replaces_only_the_tagged_pipelines(settings):
    _trace_run(settings, "c_P4-large-20261020-1", "P4", 1.0)
    _trace_run(settings, "c_P5-large-20261020-1", "P5", 0.0)
    _trace_run(settings, "c_a13_P5-large-20261127-1", "P5", 1.0)

    plain = {row.variant: row.run_id for row in load_traces(settings)}
    assert plain == {"P4": "c_P4-large-20261020-1", "P5": "c_P5-large-20261020-1"}

    tagged = {row.variant: row.run_id for row in load_traces(settings, tag="a13")}
    assert tagged == {"P4": "c_P4-large-20261020-1", "P5": "c_a13_P5-large-20261127-1"}
    assert tagged_pipelines(settings, "c_", "a13") == ["P5"]


def test_apply_tag_reads_the_chosen_thresholds(settings, monkeypatch):
    import jevbench.roles.blockC.abstain_v2 as abstain_v2

    monkeypatch.setattr(abstain_v2, "chosen_threshold", lambda setting, settings=None: 0.07)
    monkeypatch.setattr(filter_v2, "chosen_threshold", lambda setting, settings=None: 0.2)
    cfg = {"thresholds": {"abstain": 0.4, "filter": 0.5}}
    out = apply_tag(cfg, "a13f14", "original", settings)
    assert out["thresholds"] == {"abstain": 0.07, "filter": 0.2}
    assert cfg["thresholds"] == {"abstain": 0.4, "filter": 0.5}  # the input is not changed


# --- filter_v2 --------------------------------------------------------------------------------


def test_prereg_is_written_once_and_hashed(settings):
    path = write_prereg(settings, min_all_gold=0.9)
    rule, digest = load_rule(settings)
    assert rule["min_all_gold_kept"] == 0.9 and len(digest) == 16
    with pytest.raises(FileExistsError):
        write_prereg(settings)
    assert json.loads(path.read_text())["min_all_gold_kept"] == 0.9


def test_prereg_rejects_a_bad_floor(settings):
    with pytest.raises(ValueError):
        write_prereg(settings, min_all_gold=1.5)


def _q(qid: str, answerable: bool, passages, pool=None) -> QuestionScores:
    reached = sum(1 for _, gold, _ in passages if gold)
    return QuestionScores(qid, answerable, list(passages), reached if pool is None else pool)


def test_retention_counts_gold_like_the_pipeline_filter():
    questions = [
        _q("a", True, [(0.9, True, 100), (0.3, True, 100), (0.1, False, 100)]),
        _q("b", True, [(0.6, True, 100), (None, False, 100)]),  # invalid answer: dropped
        _q("c", False, [(0.9, False, 100)]),                  # gold-removed: not scored
    ]
    at_half = retention(questions, 0.5)
    assert at_half["questions"] == 2
    assert at_half["all_gold_kept"] == 0.5          # a loses its 0.3 gold passage
    assert at_half["gold_recall"] == pytest.approx(2 / 3)
    assert at_half["passages_kept"] == pytest.approx(2 / 5)
    assert retention(questions, 0.3)["all_gold_kept"] == 1.0   # P(true) >= threshold keeps


def test_retention_of_pool_counts_gold_lost_before_the_filter():
    questions = [_q("a", True, [(0.9, True, 10)], pool=2)]
    point = retention(questions, 0.5)
    assert point["all_gold_kept"] == 1.0
    assert point["all_gold_kept_of_pool"] == 0.0


def test_of_pool_counts_a_question_whose_gold_never_reached_the_filter():
    questions = [_q("a", True, [(0.9, True, 10)]), _q("b", True, [(0.9, False, 10)], pool=1)]
    point = retention(questions, 0.5)
    assert point["questions"] == 1 and point["all_gold_kept"] == 1.0
    assert point["questions_with_gold_in_pool"] == 2 and point["all_gold_kept_of_pool"] == 0.5


def test_choose_takes_the_highest_threshold_above_the_floor():
    rule = {"min_all_gold_kept": 0.9}
    points = [{"threshold": t, "all_gold_kept": k} for t, k in [(0.1, 1.0), (0.2, 0.95), (0.3, 0.85)]]
    assert choose(points, rule)["threshold"] == 0.2 and choose(points, rule)["feasible"]
    low = choose([{"threshold": 0.1, "all_gold_kept": 0.5}, {"threshold": 0.2, "all_gold_kept": 0.4}], rule)
    assert low["threshold"] == 0.1 and low["feasible"] is False


def _row(role, example_id, question, gold, prob=None, valid=True, **meta):
    return CallLog(run_id="r", test_block="C", role=role, example_id=example_id, dataset="d",
                   model_requested="typesafe/jev-1.14", prob_method="jev", valid_output=valid,
                   gold_label=gold, input_tokens=50,
                   meta={"question_id": question, "positive_prob": prob, **meta})


def _dev_rows():
    rows = []
    # q1: two gold passages, one weak (0.35); q2: one gold (0.8); q3 is a gold-removed copy.
    for q, docs in {"q1": [("d0", True, 0.9), ("d1", True, 0.35), ("d2", False, 0.1)],
                    "q2": [("d0", True, 0.8), ("d1", False, 0.6)],
                    "q3": [("d0", False, 0.7)]}.items():
        for doc, gold, prob in docs:
            rows.append(_row("rerank", f"{q}::{doc}", q, int(gold), doc_id=doc))
            rows.append(_row("filter", f"{q}::{doc}", q, gold, prob, doc_id=doc))
        rows.append(_row("abstain", q, q, q != "q3"))
    return rows


def test_question_scores_reads_abstain_and_trace_rows_and_dedupes():
    rows = _dev_rows()
    rows.append(_row("rerank", "q1::d1", "q1", 1, doc_id="d1"))  # bridge rule logs a passage twice
    scores = {q.question_id: q for q in question_scores(rows)}
    assert scores["q1"].gold_in_pool == 2 and len(scores["q1"].passages) == 3
    assert scores["q3"].answerable is False
    trace = [CallLog(run_id="r", role="trace", example_id="q1", dataset="d", model_requested="g",
                     meta={"answerable": True})]
    filt = [r for r in _dev_rows() if r.role == "filter" and r.meta["question_id"] == "q1"]
    assert question_scores(filt + trace)[0].answerable is True


def test_question_scores_refuses_unknown_answerability():
    rows = [r for r in _dev_rows() if r.role == "filter"]
    with pytest.raises(ValueError):
        question_scores(rows)


def test_select_dev_and_offline_test_end_to_end(settings):
    write_prereg(settings, min_all_gold=1.0)
    for setting in ("original", "hotpotqa", "2wiki"):
        dev = JsonlLogger(f"cx_abstaindev-{setting}-dev-20261127-1", settings)
        for row in _dev_rows():
            dev.write(row)
        prefix = "c_" if setting == "original" else f"cx_{setting}_"
        test = JsonlLogger(f"{prefix}P4-large-20261020-1", settings)
        for row in _dev_rows():
            if row.role == "abstain":  # test logs carry answerability on trace rows instead
                row = CallLog(run_id="r", role="trace", example_id=row.example_id, dataset="d",
                              model_requested="g", meta={"answerable": _is_answerable(row)})
            test.write(row)
    old = {"original": 0.5, "hotpotqa": 0.5, "2wiki": 0.5}
    path = filter_v2.select_dev(settings, old_thresholds=old)
    payload = json.loads(path.read_text())
    chosen = payload["settings"]["2wiki"]["chosen"]
    # Every answerable question keeps all its gold up to 0.35; the grid point below that is 0.35.
    assert chosen["threshold"] == 0.35 and chosen["feasible"]
    assert payload["settings"]["2wiki"]["old_point"]["all_gold_kept"] == 0.5
    assert path.with_suffix(".md").exists()
    assert filter_v2.chosen_threshold("original", settings) == 0.35

    out = json.loads(filter_v2.offline_test(settings).read_text())
    assert out["settings"]["hotpotqa"]["old"]["all_gold_kept"] == 0.5
    assert out["settings"]["hotpotqa"]["new"]["all_gold_kept"] == 1.0
    assert out["rule_sha256_16"] == payload["rule_sha256_16"]


def _is_answerable(row: CallLog) -> bool:
    return str(row.gold_label).lower() in ("true", "1")


def test_chosen_threshold_needs_the_dev_result(settings):
    with pytest.raises(FileNotFoundError):
        filter_v2.chosen_threshold("original", settings)


def test_run_block_c_accepts_a_filter_threshold():
    import inspect

    from jevbench.roles.blockC.run import run_block_c

    assert "filter_threshold" in inspect.signature(run_block_c).parameters
