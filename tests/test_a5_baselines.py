from jevbench.analysis.a5_baselines import (
    Unit,
    any_span,
    bootstrap,
    claims_from_spans,
    overlaps,
    point_metrics,
)
from jevbench.data.claims import label_claims, split_sentences


def test_overlap_is_half_open():
    assert overlaps(0, 10, 9, 12)
    assert not overlaps(0, 10, 10, 12)
    assert not overlaps(5, 10, 0, 5)


def test_spans_map_to_overlapping_sentences():
    answer = "Paris is the capital. The population is 69 million. It is in Europe."
    sentences = split_sentences(answer)
    assert len(sentences) == 3
    start = answer.index("69 million")
    spans = [{"start": start, "end": start + len("69 million"), "confidence": 0.9}]
    mapped = claims_from_spans([(s, e) for _, s, e in sentences], spans)
    assert [flag for flag, _ in mapped] == [False, True, False]
    assert mapped[1][1] == 0.9 and mapped[0][1] == 0.0


def test_span_mapping_matches_gold_rule():
    """A predicted span equal to a gold span flags exactly the claims the gold marks unsupported."""
    answer = "First claim here. Second claim spans. Into the third one. Fourth is fine."
    start = answer.index("spans.")
    end = answer.index("third") + len("third")
    gold = label_claims(answer, [(start, end)])
    mapped = claims_from_spans([(s, e) for _, s, e in split_sentences(answer)],
                               [{"start": start, "end": end, "confidence": 0.7}])
    assert [flag for flag, _ in mapped] == [not claim.supported for claim in gold] == [False, True, True, False]


def test_any_span_for_per_claim_mode():
    assert any_span([]) == (False, 0.0)
    assert any_span([{"start": 0, "end": 3, "confidence": 0.4}, {"start": 5, "end": 6, "confidence": 0.8}]) \
        == (True, 0.8)


def test_answer_is_hallucinated_when_any_claim_is_flagged():
    units = [
        Unit("a", [True, False], [True, False], [0.9, 0.1], True, True),
        Unit("b", [False, False], [False, True], [0.2, 0.6], False, True),
        Unit("c", [False], [False], [0.1], False, False),
    ]
    m = point_metrics(units)
    assert m["claims"] == 5 and m["answers"] == 3
    assert m["claim_precision"] == 0.5 and m["claim_recall"] == 1.0
    assert m["answer_precision"] == 0.5 and m["answer_recall"] == 1.0
    stats = bootstrap({"x": units, "y": units}, n=20, reference="y")
    assert stats["x"]["minus_y"]["claim_f1"]["delta"] == 0.0
