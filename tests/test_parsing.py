from jevbench.clients.base import CallResult
from jevbench.engine.parsing import parse_jev, parse_llm
from jevbench.engine.types import QuestionSpec

NOUL = QuestionSpec("is_bug", "noul", "Is it a bug?", {"true": "broken", "false": "not broken"})
SCORE = QuestionSpec("relevance", "score", "How relevant?", ["not", "partly", "fully"])


def _result(body, ok=True, status=200):
    return CallResult(ok=ok, status=status, body=body, t_start=1.0, t_end=1.5)


def test_parse_jev_noul():
    body = {"model": "typesafe/jev-1.14-20261014", "provider": "TypeSafe",
            "answers": {"is_bug": {"type": "noul", "noul": 0.96}},
            "usage": {"input_tokens": 100, "output_tokens": 10, "cost": 0.00001}}
    decision = parse_jev(NOUL, _result(body), "ex1", "typesafe/jev-1.14")
    assert decision.valid
    assert decision.label == "true"
    assert decision.positive_prob == 0.96
    assert abs(decision.probabilities["false"] - 0.04) < 1e-9
    assert decision.prob_method == "jev"


def test_parse_jev_score():
    body = {"answers": {"relevance": {
        "type": "score", "score": 1.7, "confidence": 0.8,
        "probabilities": {"0": 0.1, "1": 0.2, "2": 0.7},
    }}}
    decision = parse_jev(SCORE, _result(body), "ex1", "typesafe/jev-1.14")
    assert decision.valid
    assert decision.score == 1.7
    assert decision.label == "2"
    assert decision.confidence == 0.8


def test_parse_jev_failed_call():
    decision = parse_jev(NOUL, _result({}, ok=False, status=500), "ex1", "m")
    assert not decision.valid


def test_parse_llm_with_logprobs():
    body = {"choices": [{
        "message": {"content": '{"label": "true"}'},
        "logprobs": {"content": [
            {"token": "{", "top_logprobs": []},
            {"token": "true", "top_logprobs": [
                {"token": " true", "logprob": -0.1},
                {"token": " false", "logprob": -2.3},
            ]},
        ]},
    }]}
    decision = parse_llm(NOUL, _result(body), "ex1", "some/model")
    assert decision.valid
    assert decision.label == "true"
    assert decision.prob_method == "m1"
    assert decision.probabilities["true"] > decision.probabilities["false"]


def test_parse_llm_without_logprobs_falls_back():
    body = {"choices": [{"message": {"content": '{"label": "false"}'}}]}
    decision = parse_llm(NOUL, _result(body), "ex1", "some/model")
    assert decision.valid
    assert decision.prob_method == "argmax_only"
    assert decision.positive_prob == 0.0


def test_parse_llm_invalid_label():
    body = {"choices": [{"message": {"content": '{"label": "maybe"}'}}]}
    assert not parse_llm(NOUL, _result(body), "ex1", "m").valid


def test_parse_llm_broken_json():
    body = {"choices": [{"message": {"content": "not json"}}]}
    assert not parse_llm(NOUL, _result(body), "ex1", "m").valid
