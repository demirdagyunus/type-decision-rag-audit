from jevbench.data.claims import label_claims, split_sentences


def test_split_returns_offsets_into_original():
    text = "Alpha is one. Beta is two."
    sentences = split_sentences(text)
    assert [s for s, _, _ in sentences] == ["Alpha is one.", "Beta is two."]
    for sentence, start, end in sentences:
        assert text[start:end].strip() == sentence


def test_claim_overlapping_span_is_unsupported():
    text = "The capital is Paris. The population is nine million."
    sentences = split_sentences(text)
    _, _, end = sentences[0]
    claims = label_claims(text, [(end + 1, end + 5)])
    assert [claim.supported for claim in claims] == [True, False]


def test_no_spans_means_fully_supported():
    claims = label_claims("Just one clean sentence.", [])
    assert len(claims) == 1
    assert claims[0].supported
