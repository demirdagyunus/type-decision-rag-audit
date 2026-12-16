"""Score a question once, then build the context for any (top-k, filter, prompt) condition.

Jev scores every passage in the pool: relevance and P(bridge) for the ranking, and
P(needed) under the standard and the bridge-aware filter prompt. Contexts for each
condition are derived from those scores without new calls, so every condition sees
the same decisions and differs only in how they are used.
"""

import asyncio
from dataclasses import dataclass, field

from jevbench.data.types import Passage, QAExample
from jevbench.engine.types import Decision
from jevbench.logging.schema import CallLog
from jevbench.roles.a1_rerank.questions import BRIDGE_SPEC
from jevbench.roles.a1_rerank.questions import SPEC as RERANK_SPEC
from jevbench.roles.a2_filter.questions import BRIDGE_AWARE_SPEC
from jevbench.roles.a2_filter.questions import SPEC as FILTER_SPEC
from jevbench.roles.blockC.stages import (
    StageDeps,
    _rows,
    combine_rerank_scores,
    filter_items,
    generate,
    rerank_items,
)

PROMPTS = ("standard", "bridge")


@dataclass
class ScoredQuestion:
    example: QAExample
    relevance: list[Decision]
    bridge: list[Decision]
    needed: dict[str, dict[str, float | None]] = field(default_factory=dict)  # prompt -> doc -> P


@dataclass(frozen=True)
class Condition:
    top_k: int
    filter: float | None
    prompt: str
    gold_added: bool = False

    @property
    def name(self) -> str:
        cut = "none" if self.filter is None else f"{self.filter:g}"
        tag = f"k{self.top_k}-f{cut}"
        if self.filter is not None:
            tag += f"-{self.prompt}"
        return tag + ("+gold" if self.gold_added else "")


def _prob(decision: Decision) -> float | None:
    return decision.positive_prob if decision.valid else None


async def score_question(example: QAExample, deps: StageDeps,
                         prompts: tuple[str, ...] = PROMPTS) -> tuple[ScoredQuestion, list[CallLog]]:
    items = rerank_items(example)
    std_items = filter_items(example, example.passages)
    bridge_items = filter_items(example, example.passages, bridge_aware=True)
    model = deps.jev_model
    calls = [deps.jev.run(RERANK_SPEC, items, model), deps.jev.run(BRIDGE_SPEC, items, model)]
    if "standard" in prompts:
        calls.append(deps.jev.run(FILTER_SPEC, std_items, model))
    if "bridge" in prompts:
        calls.append(deps.jev.run(BRIDGE_AWARE_SPEC, bridge_items, model))
    results = await asyncio.gather(*calls)
    relevance, bridge = results[0], results[1]
    rows = _rows(deps, relevance, items, RERANK_SPEC, "rerank")
    rows += _rows(deps, bridge, items, BRIDGE_SPEC, "rerank_bridge")
    scored = ScoredQuestion(example, relevance, bridge)
    offset = 2
    for prompt, spec, prompt_items in (("standard", FILTER_SPEC, std_items),
                                       ("bridge", BRIDGE_AWARE_SPEC, bridge_items)):
        if prompt not in prompts:
            continue
        decisions = results[offset]
        offset += 1
        scored.needed[prompt] = {
            item.meta["doc_id"]: _prob(decision) for item, decision in zip(prompt_items, decisions, strict=True)
        }
        rows += _rows(deps, decisions, prompt_items, spec, f"filter_{prompt}")
    return scored, rows


def ranked(scored: ScoredQuestion, rule: str) -> list[Passage]:
    pairs = [
        (combine_rerank_scores(rel, br, rule), index, passage)
        for index, (rel, br, passage) in enumerate(
            zip(scored.relevance, scored.bridge, scored.example.passages, strict=True))
    ]
    return [passage for _, _, passage in sorted(pairs, key=lambda pair: (-pair[0], pair[1]))]


def with_gold(example: QAExample, passages: list[Passage]) -> list[Passage]:
    """Append the supporting passages the context lost, in pool order."""
    kept = {passage.doc_id for passage in passages}
    missing = [p for p in example.passages if p.doc_id in example.supporting_ids and p.doc_id not in kept]
    return passages + missing


def context_for(scored: ScoredQuestion, condition: Condition, rule: str = "relevance") -> list[Passage]:
    head = ranked(scored, rule)[: condition.top_k]
    if condition.filter is not None:
        probs = scored.needed[condition.prompt]
        head = [p for p in head if (probs.get(p.doc_id) or 0.0) >= condition.filter]
    return with_gold(scored.example, head) if condition.gold_added else head


def gold_recall(example: QAExample, passages: list[Passage]) -> tuple[float, bool]:
    """Share of supporting passages kept, and whether all of them were."""
    if not example.supporting_ids:
        return 1.0, True
    kept = sum(p.doc_id in example.supporting_ids for p in passages)
    return kept / len(example.supporting_ids), kept == len(example.supporting_ids)


class Generations:
    """One generation per (model, question, context), shared by every condition."""

    def __init__(self, deps: StageDeps) -> None:
        self.deps = deps
        self._done: dict[tuple, asyncio.Task] = {}

    async def answer(self, example: QAExample, passages: list[Passage], model: str) -> tuple[str, list[CallLog]]:
        key = (model, example.example_id, tuple(p.doc_id for p in passages))
        task = self._done.get(key)
        if task is None:
            task = asyncio.ensure_future(generate(example, passages, model, self.deps))
            self._done[key] = task
            return await task
        answer, _ = await task
        return answer, []
