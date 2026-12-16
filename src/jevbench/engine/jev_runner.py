"""Run a QuestionSpec over DecisionItems on Jev.

Items that share a `group_key` are packed into one request (fan-out): the state is sent
once and each item becomes its own named question, which is how Jev prices and times a
batch. Pointwise items (empty group key) get one request each.
"""

import asyncio
from collections import defaultdict
from typing import Any

from jevbench.clients.base import CallResult
from jevbench.clients.jev import JevClient
from jevbench.engine.parsing import parse_jev
from jevbench.engine.types import Decision, DecisionItem, QuestionSpec


def _group(items: list[DecisionItem]) -> dict[str, list[DecisionItem]]:
    groups: dict[str, list[DecisionItem]] = defaultdict(list)
    for index, item in enumerate(items):
        groups[item.group_key or f"__single_{index}"].append(item)
    return groups


def _fanout_questions(spec: QuestionSpec, group: list[DecisionItem]) -> dict[str, Any]:
    questions = {}
    for position, item in enumerate(group):
        question = spec.jev_question()
        question["instructions"] = (
            f"{spec.instructions}\n\nThis question is about item `{position}` "
            f"in the `items` list of the state."
        )
        questions[f"q{position}"] = question
    return questions


class JevRunner:
    def __init__(self, client: JevClient, concurrency: int = 16) -> None:
        self.client = client
        self.semaphore = asyncio.Semaphore(concurrency)

    async def _one(self, model: str, state: Any, questions: dict[str, Any], salt: str,
                   extra: dict[str, Any] | None = None) -> CallResult:
        async with self.semaphore:
            return await self.client.decide(model, state, questions, extra=extra, salt=salt)

    async def run(self, spec: QuestionSpec, items: list[DecisionItem], model: str,
                  salt: str = "", extra: dict[str, Any] | None = None) -> list[Decision]:
        groups = _group(items)
        keys = list(groups)

        async def run_group(key: str) -> list[Decision]:
            group = groups[key]
            if len(group) == 1 and key.startswith("__single_"):
                item = group[0]
                result = await self._one(model, item.state, {spec.name: spec.jev_question()}, salt, extra)
                return [parse_jev(spec, result, item.example_id, model)]

            state = {"items": [item.state for item in group]}
            result = await self._one(model, state, _fanout_questions(spec, group), salt, extra)
            return [
                parse_jev(spec, result, item.example_id, model, answer_key=f"q{position}")
                for position, item in enumerate(group)
            ]

        grouped = await asyncio.gather(*(run_group(key) for key in keys))
        by_id = {decision.example_id: decision for batch in grouped for decision in batch}
        return [by_id[item.example_id] for item in items]
