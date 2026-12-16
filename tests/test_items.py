from jevbench.data.types import ClaimLabel, GroundednessExample, Passage, QAExample
from jevbench.roles.a2_filter.items import to_items as a2_items
from jevbench.roles.a4_abstention.items import hotpot_ablation
from jevbench.roles.a5_groundedness.items import to_items as a5_items


def _hotpot():
    return QAExample(
        example_id="h1", dataset="hotpotqa", question="q",
        passages=[Passage(f"h1#{i}", f"text {i}", f"title {i}") for i in range(4)],
        supporting_ids={"h1#0", "h1#1"}, stratum="multi_hop",
    )


def test_a2_gold_matches_supporting_passages():
    items = a2_items([_hotpot()])
    assert len(items) == 4
    gold = {item.meta["doc_id"]: item.gold for item in items}
    assert gold == {"h1#0": True, "h1#1": True, "h1#2": False, "h1#3": False}


def test_hotpot_ablation_removes_gold_passages():
    variants = hotpot_ablation([_hotpot()])
    assert [v.answerable for v in variants] == [True, False]
    removed = variants[1]
    assert {p.doc_id for p in removed.passages} == {"h1#2", "h1#3"}
    assert removed.stratum == "unanswerable"


def test_a5_claims_share_group_key_for_fanout():
    example = GroundednessExample(
        example_id="r1", dataset="ragtruth", context="ctx", response="resp",
        claims=[ClaimLabel("c0", True), ClaimLabel("c1", False)], hallucinated=True,
    )
    items = a5_items([example], fanout=True)
    assert len(items) == 2
    assert {item.group_key for item in items} == {"r1"}
    assert [item.gold for item in items] == [True, False]

    pointwise = a5_items([example], fanout=False)
    assert all(item.group_key == "" for item in pointwise)
