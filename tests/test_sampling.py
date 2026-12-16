from jevbench.data.sampling import split_dev_test
from jevbench.data.types import QAExample


def _examples(n, stratum):
    return [
        QAExample(example_id=f"{stratum}-{i}", dataset="d", question="q", stratum=stratum)
        for i in range(n)
    ]


def test_split_sizes_and_disjoint():
    items = _examples(100, "easy")
    dev, test = split_dev_test(items, dev_size=10, test_size=30, seed=42)
    assert len(dev) == 10
    assert len(test) == 30
    assert not {e.example_id for e in dev} & {e.example_id for e in test}


def test_stratified_split_keeps_both_strata():
    items = _examples(50, "easy") + _examples(50, "hard")
    dev, test = split_dev_test(items, 20, 40, seed=1, stratum_of=lambda e: e.stratum)
    assert {e.stratum for e in dev} == {"easy", "hard"}
    assert {e.stratum for e in test} == {"easy", "hard"}


def test_split_is_reproducible():
    items = _examples(80, "easy")
    first = split_dev_test(items, 10, 20, seed=7)
    second = split_dev_test(items, 10, 20, seed=7)
    assert [e.example_id for e in first[1]] == [e.example_id for e in second[1]]


def test_stratified_split_of_retrieval_examples_is_order_stable():
    """RetrievalExample has no example_id; the key must come from query.query_id, not id()."""
    import copy

    from jevbench.data.types import Query, RetrievalExample

    items = [
        RetrievalExample(query=Query(query_id=str(i), text="q", stratum=""), candidates=[], qrels={},
                         dataset="d")
        for i in range(60)
    ]
    first = split_dev_test(items, 10, 20, seed=42, stratum_of=lambda ex: ex.query.query_id)
    second = split_dev_test(copy.deepcopy(items), 10, 20, seed=42, stratum_of=lambda ex: ex.query.query_id)
    assert [e.query.query_id for e in first[1]] == [e.query.query_id for e in second[1]]
