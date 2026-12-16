"""Turn a Jev or LLM response into a Decision."""

import json
from typing import Any

from jevbench.clients.base import CallResult
from jevbench.engine.types import Decision, QuestionSpec
from jevbench.probs.logprob import label_distribution


def _expected_index(probabilities: dict[str, float], labels: list[str]) -> float:
    return sum(index * probabilities.get(label, 0.0) for index, label in enumerate(labels))


def parse_jev(spec: QuestionSpec, result: CallResult, example_id: str, model: str,
              answer_key: str | None = None) -> Decision:
    decision = Decision(example_id=example_id, model=model, valid=False, prob_method="jev", call=result)
    if not result.ok:
        return decision
    answers = result.body.get("answers", {})
    answer = answers.get(answer_key or spec.name)
    if not isinstance(answer, dict):
        return decision
    decision.raw_answer = answer

    if spec.type == "noul" and isinstance(answer.get("noul"), (int, float)):
        prob = float(answer["noul"])
        decision.probabilities = {"false": 1.0 - prob, "true": prob}
        decision.positive_prob = prob
        decision.label = "true" if prob >= 0.5 else "false"
        decision.score = prob
        decision.valid = True
    elif spec.type == "choice" and answer.get("choice") in spec.labels:
        decision.label = str(answer["choice"])
        decision.probabilities = {k: float(v) for k, v in answer.get("probabilities", {}).items()}
        decision.confidence = float(answer.get("confidence", 0.0))
        decision.score = _expected_index(decision.probabilities, spec.labels)
        decision.valid = True
    elif spec.type == "score" and isinstance(answer.get("score"), (int, float)):
        decision.score = float(answer["score"])
        raw = {str(k): float(v) for k, v in answer.get("probabilities", {}).items()}
        decision.probabilities = {label: raw.get(label, 0.0) for label in spec.labels}
        decision.confidence = float(answer.get("confidence", 0.0))
        best = max(spec.labels, key=lambda label: decision.probabilities.get(label, 0.0))
        decision.label = best
        decision.valid = True
    return decision


def _message_content(body: dict[str, Any]) -> str:
    choices = body.get("choices") or []
    if not choices:
        return ""
    return str(choices[0].get("message", {}).get("content") or "")


def _logprobs_content(body: dict[str, Any]) -> list[dict[str, Any]] | None:
    choices = body.get("choices") or []
    if not choices:
        return None
    logprobs = choices[0].get("logprobs") or {}
    content = logprobs.get("content")
    return content if isinstance(content, list) else None


def parse_llm(spec: QuestionSpec, result: CallResult, example_id: str, model: str) -> Decision:
    decision = Decision(example_id=example_id, model=model, valid=False, call=result)
    if not result.ok:
        return decision

    try:
        parsed = json.loads(_message_content(result.body))
    except (json.JSONDecodeError, ValueError):
        return decision
    label = parsed.get("label") if isinstance(parsed, dict) else None
    if label not in spec.labels:
        return decision

    decision.label = str(label)
    decision.raw_answer = parsed
    decision.valid = True

    distribution = label_distribution(_logprobs_content(result.body), spec.labels)
    if distribution is not None:
        decision.probabilities = distribution
        decision.prob_method = "m1"
        decision.score = _expected_index(distribution, spec.labels)
        if spec.type == "noul":
            decision.positive_prob = distribution.get("true", 0.0)
    else:
        decision.prob_method = "argmax_only"
        decision.score = float(spec.labels.index(decision.label))
        if spec.type == "noul":
            decision.positive_prob = 1.0 if decision.label == "true" else 0.0
    return decision
