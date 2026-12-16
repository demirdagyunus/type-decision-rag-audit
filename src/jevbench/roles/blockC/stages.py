"""One function per RAG stage. Each returns its value and the call-log rows it produced.

Filter calls stay pointwise, with the same state shape as A2, so those Jev requests
hit the disk cache. Rerank and judging fan out: one request carries every passage or
every claim of a question.
"""

import asyncio
import time
from dataclasses import dataclass
from typing import Any, Literal, Never

from jevbench.baselines.cross_encoder import MODEL_NAME, CrossEncoderScorer
from jevbench.clients.capabilities import caps_for
from jevbench.data.claims import split_sentences
from jevbench.data.types import Passage, QAExample, Query
from jevbench.engine.jev_runner import JevRunner
from jevbench.engine.llm_runner import LLMRunner, reasoning_for
from jevbench.engine.parsing import _message_content
from jevbench.engine.run import decision_logs
from jevbench.engine.types import Decision, DecisionItem, QuestionSpec
from jevbench.engine.usage import model_returned, provider_of, usage_of
from jevbench.logging.schema import CallLog
from jevbench.roles.a1_rerank.questions import BRIDGE_SPEC
from jevbench.roles.a1_rerank.questions import SPEC as RERANK_SPEC
from jevbench.roles.a2_filter.questions import BRIDGE_AWARE_SPEC
from jevbench.roles.a2_filter.questions import SPEC as FILTER_SPEC
from jevbench.roles.a3_routing.questions import GENERATOR_TIER, QUERY_TYPE
from jevbench.roles.a4_abstention.questions import SPEC as ABSTAIN_SPEC
from jevbench.roles.a5_groundedness.questions import SPEC as JUDGE_SPEC

DecisionBackend = Literal["jev", "llm", "open"]


@dataclass
class StageDeps:
    jev: JevRunner
    llm: LLMRunner
    cross: CrossEncoderScorer | None
    cfg: dict[str, Any]
    jev_model: str
    decision_llm: str
    judge_llm: str
    run_id: str
    variant: str
    # The open decision model (Clef) on the same Decisions API as Jev, pinned to one provider.
    open_model: str = ""
    open_extra: dict[str, Any] | None = None

    def model_for(self, kind: DecisionBackend, *, judge: bool = False) -> str:
        if kind == "jev":
            return self.jev_model
        if kind == "llm":
            return self.judge_llm if judge else self.decision_llm
        if kind == "open":
            if not self.open_model:
                raise RuntimeError("an open-model pipeline needs `open_decision` in blockC.yaml")
            return self.open_model
        unexpected: Never = kind
        raise AssertionError(unexpected)


def _never(kind: DecisionBackend) -> Never:
    unexpected: Never = kind
    raise AssertionError(unexpected)


async def _decide(deps: StageDeps, spec: QuestionSpec, items: list[DecisionItem],
                  kind: DecisionBackend, *, judge: bool = False) -> list[Decision]:
    model = deps.model_for(kind, judge=judge)
    if kind == "jev":
        return await deps.jev.run(spec, items, model)
    if kind == "open":
        return await deps.jev.run(spec, items, model, extra=deps.open_extra)
    if kind == "llm":
        caps = caps_for(model)
        return await deps.llm.run(
            spec, items, model, caps=caps, variant="V1", logprobs=False, prob_method="argmax_only",
        )
    return _never(kind)


def _rows(deps: StageDeps, decisions: list[Decision], items: list[DecisionItem],
          spec: QuestionSpec, role: str) -> list[CallLog]:
    rows = decision_logs(
        decisions, items, spec, deps.run_id, role, variant=deps.variant, test_block="C",
        request_params={"pipeline": deps.variant, "stage": role},
    )
    for row in rows:
        row.meta["question_id"] = row.meta.get("question_id", "")
    return rows


def _passages(example: QAExample) -> dict[str, Passage]:
    return {passage.doc_id: passage for passage in example.passages}


def _rank_score(decision: Decision) -> float:
    if not decision.valid or decision.score is None:
        return float("-inf")
    return float(decision.score)


RERANK_TOP_LEVEL = len(RERANK_SPEC.criteria) - 1


def combine_rerank_scores(relevance: Decision, bridge: Decision | None, rule: str) -> float:
    """Relevance scaled to 0–1, merged with P(bridge). An invalid bridge answer counts as 0."""
    base = _rank_score(relevance)
    if rule == "relevance" or bridge is None:
        return base
    scaled = base / RERANK_TOP_LEVEL if base != float("-inf") else 0.0
    p_bridge = bridge.positive_prob if bridge.valid and bridge.positive_prob is not None else 0.0
    if rule == "max":
        return max(scaled, p_bridge)
    if rule == "mean":
        return (scaled + p_bridge) / 2
    raise ValueError(f"unknown rerank combine rule {rule!r}")


def rerank_items(example: QAExample) -> list[DecisionItem]:
    return [
        DecisionItem(
            example_id=f"{example.example_id}::{passage.doc_id}",
            dataset=example.dataset,
            state={"query": example.question, "passage": {"title": passage.title, "text": passage.text}},
            gold=int(passage.doc_id in example.supporting_ids),
            stratum=example.stratum,
            group_key=example.example_id,
            meta={"query_id": example.example_id, "doc_id": passage.doc_id,
                  "question_id": example.example_id},
        )
        for passage in example.passages
    ]


def filter_items(example: QAExample, passages: list[Passage], *, bridge_aware: bool = False) -> list[DecisionItem]:
    """Pointwise, matching the A2 request body so Jev answers replay from cache.

    `bridge_aware` adds the titles of the rest of the pool, for BRIDGE_AWARE_SPEC.
    """
    def state(passage: Passage) -> dict[str, Any]:
        body: dict[str, Any] = {
            "question": example.question, "passage": {"title": passage.title, "text": passage.text},
        }
        if bridge_aware:
            body["other_titles"] = [p.title for p in example.passages if p.doc_id != passage.doc_id]
        return body

    return [
        DecisionItem(
            example_id=f"{example.example_id}::{passage.doc_id}",
            dataset=example.dataset,
            state=state(passage),
            gold=passage.doc_id in example.supporting_ids,
            stratum=example.stratum,
            meta={"query_id": example.example_id, "doc_id": passage.doc_id,
                  "question_id": example.example_id},
        )
        for passage in passages
    ]


def context_payload(passages: list[Passage]) -> list[dict[str, str]]:
    return [{"title": passage.title, "text": passage.text} for passage in passages]


def context_text(passages: list[Passage]) -> str:
    return "\n\n".join(f"{passage.title}\n{passage.text}".strip() for passage in passages)


def context_tokens(passages: list[Passage]) -> int:
    return sum(len(f"{passage.title} {passage.text}") for passage in passages) // 4


async def rerank(
    example: QAExample, kind: str, top_k: int, deps: StageDeps,
) -> tuple[list[Passage], list[CallLog]]:
    by_id = _passages(example)
    if kind == "none":
        return list(example.passages[:top_k]), []
    if kind == "cross":
        return _cross_rerank(example, top_k, deps, by_id)
    if kind in ("jev", "llm", "open"):
        items = rerank_items(example)
        rule = str(deps.cfg.get("rerank", {}).get("combine", "relevance"))
        if rule == "relevance":
            decisions = await _decide(deps, RERANK_SPEC, items, kind)
            bridges: list[Decision | None] = [None] * len(items)
        else:
            decisions, bridge_decisions = await asyncio.gather(
                _decide(deps, RERANK_SPEC, items, kind), _decide(deps, BRIDGE_SPEC, items, kind),
            )
            bridges = list(bridge_decisions)
        scores = [combine_rerank_scores(rel, bridge, rule)
                  for rel, bridge in zip(decisions, bridges, strict=True)]
        ordered = sorted(zip(items, scores, strict=True), key=lambda pair: pair[1], reverse=True)
        kept = [by_id[item.meta["doc_id"]] for item, _ in ordered[:top_k]]
        rows = _rows(deps, decisions, items, RERANK_SPEC, "rerank")
        for row, score in zip(rows, scores, strict=True):
            row.meta["combined_score"] = score
            row.meta["combine_rule"] = rule
        if rule != "relevance":
            rows += _rows(deps, [b for b in bridges if b is not None], items, BRIDGE_SPEC, "rerank_bridge")
        return kept, rows
    raise ValueError(f"unknown reranker {kind!r}")


def _cross_rerank(example: QAExample, top_k: int, deps: StageDeps,
                  by_id: dict[str, Passage]) -> tuple[list[Passage], list[CallLog]]:
    if deps.cross is None:
        raise RuntimeError("P2 needs the cross-encoder scorer")

    started = time.perf_counter()
    scores = deps.cross.score(Query(example.example_id, example.question), example.passages)
    elapsed = (time.perf_counter() - started) * 1000
    ordered = sorted(zip(example.passages, scores, strict=True), key=lambda pair: pair[1], reverse=True)
    kept = [passage for passage, _ in ordered[:top_k]]
    row = CallLog(
        run_id=deps.run_id, test_block="C", role="rerank", variant=deps.variant,
        example_id=example.example_id, dataset=example.dataset, stratum=example.stratum,
        model_requested=MODEL_NAME, prob_method="local", valid_output=True,
        decision=[passage.doc_id for passage in kept], latency_ms=elapsed,
        meta={"question_id": example.example_id, "scores": [float(score) for _, score in ordered]},
    )
    return [by_id[passage.doc_id] for passage in kept], [row]


async def filter_passages(example: QAExample, passages: list[Passage], kind: DecisionBackend,
                          deps: StageDeps) -> tuple[list[Passage], list[CallLog]]:
    bridge_aware = deps.cfg.get("filter_prompt", "standard") == "bridge"
    spec = BRIDGE_AWARE_SPEC if bridge_aware else FILTER_SPEC
    items = filter_items(example, passages, bridge_aware=bridge_aware)
    if not items:
        return [], []
    decisions = await _decide(deps, spec, items, kind)
    threshold = float(deps.cfg["thresholds"]["filter"])
    kept = [
        _passages(example)[item.meta["doc_id"]]
        for item, decision in zip(items, decisions, strict=True)
        if decision.valid and decision.positive_prob is not None and decision.positive_prob >= threshold
    ]
    return kept, _rows(deps, decisions, items, spec, "filter")


async def sufficiency(example: QAExample, passages: list[Passage], kind: DecisionBackend,
                      deps: StageDeps) -> tuple[float | None, list[CallLog]]:
    """P(context is sufficient), or None when the answer was unusable."""
    item = DecisionItem(
        example_id=example.example_id, dataset=example.dataset, stratum=example.stratum,
        state={"question": example.question, "context": context_payload(passages)},
        gold=bool(example.answerable),
        meta={"question_id": example.example_id, "n_passages": len(passages)},
    )
    decisions = await _decide(deps, ABSTAIN_SPEC, [item], kind)
    decision = decisions[0]
    prob = decision.positive_prob if decision.valid else None
    return prob, _rows(deps, decisions, [item], ABSTAIN_SPEC, "abstain")


def hands_off(prob: float | None, threshold: float) -> bool:
    """An unusable probability fails open: the pipeline still generates, and the log shows it."""
    return prob is not None and prob < threshold


async def abstain(example: QAExample, passages: list[Passage], kind: DecisionBackend,
                  deps: StageDeps) -> tuple[bool, list[CallLog]]:
    prob, rows = await sufficiency(example, passages, kind, deps)
    return hands_off(prob, float(deps.cfg["thresholds"]["abstain"])), rows


ROUTE_QUESTIONS: dict[str, tuple[QuestionSpec, str]] = {
    "tier": (GENERATOR_TIER, "large"),
    "multi_hop": (QUERY_TYPE, "multi_hop"),
}


def route_item(example: QAExample, passages: list[Passage], question: str) -> DecisionItem:
    state: dict[str, Any] = {"question": example.question}
    if question == "tier":
        state["context"] = context_payload(passages)
    return DecisionItem(
        example_id=example.example_id, dataset=example.dataset, stratum=example.stratum,
        state=state, gold=None, meta={"question_id": example.example_id},
    )


def large_probability(decision: Decision, large_label: str) -> float | None:
    probabilities = decision.probabilities or {}
    if large_label in probabilities:
        return float(probabilities[large_label])
    if decision.valid and decision.label is not None:
        return 1.0 if decision.label == large_label else 0.0
    return None


def tier_for(p_large: float | None, threshold: float) -> str:
    """A missing probability falls through to large."""
    if p_large is None:
        return "large"
    return "large" if p_large >= threshold else "small"


async def route(example: QAExample, passages: list[Passage], deps: StageDeps) -> tuple[str, list[CallLog]]:
    """Returns 'small' or 'large': large when P(large) reaches `thresholds.route_large`."""
    question = str(deps.cfg.get("route_question", "tier"))
    spec, large_label = ROUTE_QUESTIONS[question]
    item = route_item(example, passages, question)
    decisions = await _decide(deps, spec, [item], "jev")
    p_large = large_probability(decisions[0], large_label)
    tier = tier_for(p_large, float(deps.cfg["thresholds"]["route_large"]))
    rows = _rows(deps, decisions, [item], spec, "route")
    rows[0].meta["p_large"] = p_large
    return tier, rows


def generation_body(model: str, messages: list[dict[str, str]], max_tokens: int) -> dict[str, Any]:
    caps = caps_for(model)
    provider: dict[str, Any] = {"allow_fallbacks": False, "require_parameters": True}
    if caps.provider:
        provider["order"] = [caps.provider]
    if caps.quantization:
        provider["quantizations"] = [caps.quantization]
    body: dict[str, Any] = {
        "model": model, "messages": messages, "max_tokens": max_tokens, "provider": provider,
    }
    if caps.allows("temperature"):
        body["temperature"] = 0
    reasoning = reasoning_for("V1", caps)
    if reasoning:
        body["reasoning"] = reasoning
    return body


def answer_messages(example: QAExample, passages: list[Passage]) -> list[dict[str, str]]:
    context = context_text(passages) or "(no context)"
    return [
        {"role": "system", "content": (
            "You answer a question using only the context. Reply with the short answer and nothing else. "
            "If the context does not contain the answer, reply with exactly: unknown"
        )},
        {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {example.question}\n\nAnswer:"},
    ]


def answer_text(body: dict[str, Any]) -> str:
    choices = body.get("choices") or []
    if not choices:
        return ""
    content = choices[0].get("message", {}).get("content")
    if isinstance(content, list):
        parts = [str(part.get("text", "")) for part in content if isinstance(part, dict)]
        return " ".join(part for part in parts if part).strip()
    if content:
        return str(content).strip()
    return _message_content(body).strip()


async def generate(example: QAExample, passages: list[Passage], model: str,
                   deps: StageDeps) -> tuple[str, list[CallLog]]:
    body = generation_body(model, answer_messages(example, passages), int(deps.cfg["max_answer_tokens"]))
    started = time.perf_counter()
    async with deps.llm.semaphore:
        result = await deps.llm.client.complete(body)
    elapsed = (time.perf_counter() - started) * 1000
    answer = answer_text(result.body) if result.ok else ""
    input_tokens, output_tokens, cost = usage_of(result)
    row = CallLog(
        run_id=deps.run_id, test_block="C", role="generate", variant=deps.variant,
        example_id=example.example_id, dataset=example.dataset, stratum=example.stratum,
        model_requested=model, model_returned=model_returned(result, model),
        provider_served=provider_of(result), request_params={"max_tokens": body["max_tokens"]},
        decision=answer, valid_output=bool(answer), prob_method="none",
        input_tokens=input_tokens, output_tokens=output_tokens, cost_usd=cost,
        t_start=result.t_start, t_end=result.t_end, latency_ms=elapsed,
        http_status=result.status, error_type=result.error_type,
        error_message=result.error_message[:500], retries=result.retries, cached=result.cached,
        meta={"question_id": example.example_id},
    )
    return answer, [row]


def claim_items(example: QAExample, passages: list[Passage], answer: str) -> list[DecisionItem]:
    context = context_text(passages)
    return [
        DecisionItem(
            example_id=f"{example.example_id}#c{index}",
            dataset=example.dataset, stratum=example.stratum,
            state={"context": context, "claim": sentence}, gold=None,
            group_key=example.example_id,
            meta={"question_id": example.example_id, "answer_id": example.example_id, "claim_index": index},
        )
        for index, (sentence, _, _) in enumerate(split_sentences(answer))
    ]


async def judge(example: QAExample, passages: list[Passage], answer: str, kind: DecisionBackend,
                deps: StageDeps) -> tuple[bool, list[CallLog]]:
    """Faithful when every claim is supported. An answer with no claim is not faithful."""
    items = claim_items(example, passages, answer)
    if not items:
        return False, []
    decisions = await _decide(deps, JUDGE_SPEC, items, kind, judge=True)
    faithful = all(decision.valid and decision.label == "true" for decision in decisions)
    return faithful, _rows(deps, decisions, items, JUDGE_SPEC, "judge")
