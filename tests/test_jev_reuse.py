from jevbench.engine.types import DecisionItem
from jevbench.logging.jsonl import JsonlLogger
from jevbench.logging.schema import CallLog
from jevbench.roles.blockB.jev_reuse import reused_rows, source_logs


def test_reuse_keeps_only_subset_rows_and_retags_them(settings):
    source = JsonlLogger("a3_routing-a3a-test-20260101-000000", settings)
    for example, warmup in (("keep", False), ("drop", False), ("warm", True)):
        source.write(CallLog(
            run_id=source.path.parent.name, role="a3_routing", example_id=example, dataset="nq",
            model_requested="typesafe/jev-1.14", valid_output=True, decision="true",
            gold_label=True, cost_usd=0.001, warmup=warmup,
        ))

    items = [DecisionItem(example_id="keep", dataset="nq", state={}, gold=True)]
    rows = reused_rows("a3a", "test", items, "b_a3a-test-x", settings)

    assert [row.example_id for row in rows] == ["keep"]
    assert rows[0].test_block == "B"
    assert rows[0].variant == "V1"
    assert rows[0].cost_usd == 0.001
    assert rows[0].run_id == "b_a3a-test-x"


def test_source_log_follows_the_dataset_not_the_newest_name(settings):
    for name, example in (
        ("a1_rerank-scifact-bm25-test-20260101-000000", "scifact-item"),
        ("a1_rerank-trec-covid-dense-test-20260102-000000", "trec-item"),
    ):
        logger = JsonlLogger(name, settings)
        logger.write(CallLog(
            run_id=name, role="a1_rerank", example_id=example, dataset="d",
            model_requested="typesafe/jev-1.14", valid_output=True, decision="0", gold_label=0,
        ))

    rows = source_logs("a1_rerank", "test", settings, dataset="scifact", retriever="bm25")
    assert [row.example_id for row in rows] == ["scifact-item"]
