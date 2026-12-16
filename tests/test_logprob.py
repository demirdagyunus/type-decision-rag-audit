from jevbench.probs.logprob import label_distribution


def _content(top):
    return [{"token": "{", "top_logprobs": []}, {"token": "label-token", "top_logprobs": top}]


def test_distribution_renormalises_over_labels():
    content = _content([
        {"token": " relevant", "logprob": -0.2},
        {"token": " partially", "logprob": -1.6},
        {"token": " unrelated-word", "logprob": -0.1},
    ])
    dist = label_distribution(content, ["not_relevant", "partially", "relevant", "highly_relevant"])
    assert dist is not None
    assert abs(sum(dist.values()) - 1.0) < 1e-9
    assert dist["relevant"] > dist["partially"] > 0
    assert dist["not_relevant"] == 0.0
    assert dist["highly_relevant"] == 0.0


def test_matches_case_and_quotes():
    content = _content([{"token": '"True"', "logprob": -0.01}])
    dist = label_distribution(content, ["false", "true"])
    assert dist == {"false": 0.0, "true": 1.0}


def test_returns_none_when_no_label_token():
    content = _content([{"token": "hello", "logprob": -0.1}])
    assert label_distribution(content, ["false", "true"]) is None


def test_empty_logprobs():
    assert label_distribution(None, ["a"]) is None
    assert label_distribution([], ["a"]) is None
