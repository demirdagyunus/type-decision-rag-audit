"""Run a QuestionSpec over DecisionItems on an OpenRouter chat model.

Variants:
  V1  one call per item, M1 token logprobs when the provider supports them
  V2  one call per batch of items, parsed back to one decision each
  V3  a short rationale or reasoning mode before the label; no calibration
  V4  self-consistency, k samples, label frequencies as probabilities

M2 (self-consistency) is also the fallback for models without logprobs, flagged per
decision so cost analysis can separate it. M3 (verbalised confidence) is intentionally
not requested: the plan treats it as poorly calibrated and report-only.
"""

import asyncio
from collections import defaultdict
from typing import Any

from jevbench.clients.base import CallResult
from jevbench.clients.capabilities import ModelCaps
from jevbench.clients.openrouter_chat import OpenRouterChatClient
from jevbench.engine.batch import batch_messages, batch_schema, label_token_positions, parse_batch_content
from jevbench.engine.parsing import _logprobs_content, _message_content, parse_llm
from jevbench.engine.prompts import json_schema_for, messages_for
from jevbench.engine.types import Decision, DecisionItem, QuestionSpec
from jevbench.probs.logprob import label_distribution
from jevbench.probs.self_consistency import frequency_distribution

M2_SAMPLES = 10
M2_TEMPERATURE = 0.7

# Reasoning models spend tokens thinking by default, so every variant other than V3
# asks for the smallest effort the provider allows.
# `exclude` keeps the reasoning trace out of the message content, so it cannot leak into
# the JSON the parser reads. `enabled: false` is the only way to stop models that reason
# by default; `minimal` effort still produces a trace long enough to hit the token cap.
REASONING_OFF = {"enabled": False, "exclude": True}
REASONING_ON = {"effort": "low", "exclude": True}


def reasoning_off_body(mode: str) -> dict[str, Any] | None:
    """The reasoning block that stops a trace, or None when the provider must not see one.

    Some endpoints reject `enabled: false` and want an effort value, or no block at all.
    `reasoning_mode` on the pinned caps records which of those the probe call accepted.
    """
    if mode in ("", "enabled_false"):
        return dict(REASONING_OFF)
    if mode == "minimal":
        return {"effort": "minimal", "exclude": True}
    if mode == "none":
        return {"effort": "none", "exclude": True}
    if mode == "omit":
        return None
    raise ValueError(f"unknown reasoning mode {mode!r}")


def reasoning_for(variant: str, caps: ModelCaps | None) -> dict[str, Any] | None:
    if caps is None or not caps.allows("reasoning"):
        return None
    if variant == "V3":
        return dict(REASONING_ON)
    return reasoning_off_body(caps.reasoning_mode)


def rationale_schema(spec: QuestionSpec) -> dict[str, Any]:
    """V3 for models without a reasoning mode: a short justification, then the label."""
    return {
        "type": "object",
        "properties": {
            "rationale": {"type": "string"},
            "label": {"type": "string", "enum": spec.labels},
        },
        "required": ["rationale", "label"],
        "additionalProperties": False,
    }


class LLMRunner:
    def __init__(self, client: OpenRouterChatClient, concurrency: int = 16) -> None:
        self.client = client
        self.semaphore = asyncio.Semaphore(concurrency)

    async def _complete(self, body: dict[str, Any], salt: str = "") -> CallResult:
        async with self.semaphore:
            return await self.client.complete(body, salt)

    def _body(self, spec: QuestionSpec, messages: list[dict[str, str]], schema: dict[str, Any],
              model: str, caps: ModelCaps | None, provider: str | None, quantization: str | None,
              variant: str, logprobs: bool, temperature: float = 0.0) -> dict[str, Any]:
        return OpenRouterChatClient.build_body(
            model, messages, schema, spec.name,
            provider=provider or (caps.provider if caps else None),
            quantization=quantization if quantization is not None else (caps.quantization if caps else None),
            temperature=temperature, logprobs=logprobs, caps=caps,
            reasoning=reasoning_for(variant, caps),
        )

    async def _m2(self, spec: QuestionSpec, item: DecisionItem, model: str, caps: ModelCaps | None,
                  provider: str | None, quantization: str | None, style: str | None,
                  salt: str, samples: int) -> Decision:
        body = self._body(
            spec, messages_for(spec, item.state, style), json_schema_for(spec),
            model, caps, provider, quantization, "V4", logprobs=False, temperature=M2_TEMPERATURE,
        )
        results = await asyncio.gather(*(
            self._complete(body, salt=f"{salt}:m2:{n}" if salt else "") for n in range(samples)
        ))
        decisions = [parse_llm(spec, result, item.example_id, model) for result in results]
        valid = [d for d in decisions if d.valid and d.label is not None]
        head = decisions[0]
        if not valid:
            return head
        labels = [d.label for d in valid if d.label is not None]
        head.probabilities = frequency_distribution(labels, spec.labels)
        head.label = max(spec.labels, key=lambda label: head.probabilities.get(label, 0.0))
        head.prob_method = "m2"
        head.score = sum(i * head.probabilities.get(label, 0.0) for i, label in enumerate(spec.labels))
        if spec.type == "noul":
            head.positive_prob = head.probabilities.get("true", 0.0)
        head.call = results[0]
        head.meta["m2_samples"] = len(valid)
        head.meta["m2_cost_usd"] = sum(
            float((result.body.get("usage") or {}).get("cost") or 0.0) for result in results
        )
        return head

    async def _pointwise(self, spec: QuestionSpec, item: DecisionItem, model: str,
                         caps: ModelCaps | None, provider: str | None, quantization: str | None,
                         variant: str, style: str | None, salt: str, logprobs: bool) -> Decision:
        schema = rationale_schema(spec) if variant == "V3" and reasoning_for(variant, caps) is None \
            else json_schema_for(spec)
        body = self._body(
            spec, messages_for(spec, item.state, style), schema,
            model, caps, provider, quantization, variant, logprobs=logprobs,
        )
        result = await self._complete(body, salt)
        decision = parse_llm(spec, result, item.example_id, model)
        if variant == "V3":
            # Logprobs of a reasoning trace are not a calibration signal (plan 3.3).
            decision.probabilities = None
            decision.prob_method = "argmax_only"
        return decision

    async def _batch(self, spec: QuestionSpec, items: list[DecisionItem], model: str,
                     caps: ModelCaps | None, provider: str | None, quantization: str | None,
                     style: str | None, salt: str, logprobs: bool) -> list[Decision]:
        body = self._body(
            spec, batch_messages(spec, items, style), batch_schema(spec, len(items)),
            model, caps, provider, quantization, "V2", logprobs=logprobs,
        )
        result = await self._complete(body, salt)
        labels = parse_batch_content(_message_content(result.body) if result.ok else "", len(items))
        windows = label_token_positions(_logprobs_content(result.body) if result.ok else None, len(items))

        decisions = []
        for index, item in enumerate(items):
            decision = Decision(example_id=item.example_id, model=model, valid=False, call=result)
            label = labels[index]
            if label in spec.labels:
                decision.label = label
                decision.valid = True
                distribution = label_distribution(windows[index], spec.labels)
                if distribution is not None:
                    decision.probabilities = distribution
                    decision.prob_method = "m1"
                    decision.score = sum(
                        i * distribution.get(name, 0.0) for i, name in enumerate(spec.labels)
                    )
                    if spec.type == "noul":
                        decision.positive_prob = distribution.get("true", 0.0)
                else:
                    decision.prob_method = "argmax_only"
                    decision.score = float(spec.labels.index(label))
                    if spec.type == "noul":
                        decision.positive_prob = 1.0 if label == "true" else 0.0
            decisions.append(decision)
        return decisions

    async def run(
        self,
        spec: QuestionSpec,
        items: list[DecisionItem],
        model: str,
        provider: str | None = None,
        quantization: str | None = None,
        prob_method: str = "m1",
        logprobs: bool = True,
        variant: str = "V1",
        caps: ModelCaps | None = None,
        style: str | None = None,
        salt: str = "",
        batch_size: int = 20,
        m2_samples: int = M2_SAMPLES,
    ) -> list[Decision]:
        if variant == "V4" or (prob_method == "m2" and variant == "V1"):
            return list(await asyncio.gather(*(
                self._m2(spec, item, model, caps, provider, quantization, style, salt, m2_samples)
                for item in items
            )))

        if variant == "V2":
            groups = group_for_batch(items, batch_size)
            grouped = await asyncio.gather(*(
                self._batch(spec, group, model, caps, provider, quantization, style, salt, logprobs)
                for group in groups
            ))
            by_id = {decision.example_id: decision for batch in grouped for decision in batch}
            return [by_id[item.example_id] for item in items]

        return list(await asyncio.gather(*(
            self._pointwise(spec, item, model, caps, provider, quantization, variant, style, salt, logprobs)
            for item in items
        )))


def group_for_batch(items: list[DecisionItem], batch_size: int) -> list[list[DecisionItem]]:
    """Group items that share a query or answer into one batch; the rest fill fixed chunks."""
    keyed: dict[str, list[DecisionItem]] = defaultdict(list)
    loose: list[DecisionItem] = []
    for item in items:
        key = item.meta.get("query_id") or item.group_key
        (keyed[key] if key else loose).append(item)
    groups = list(keyed.values())
    groups += [loose[start:start + batch_size] for start in range(0, len(loose), batch_size)]
    return [group for group in groups if group]
