"""Option-name invariance (Tang & Zheng 2026, checklist item T3) on A2 and A4.

The noul questions have fixed `true`/`false` labels, so the test re-asks the same items as a
two-option Choice whose option *descriptions* are the noul criteria and whose option *names*
vary:

  semantic   names that match the descriptions (e.g. needed / not_needed)
  neutral    A / B
  swapped    the semantic names attached to the opposite descriptions
  reversed   semantic names, the negative option listed first

The positive option is always the one carrying the noul `true` description, so every variant
maps back to the same yes/no decision. A model that reads the definitions should give the
same decision in every variant; one that reads the names flips on `swapped`. The noul answer
already in the Block B V1 log is the reference. Items: the Block B test subsets (A2: the first
20 frozen queries × 10 passages; A4: all 150). Models: Jev and Clef-Flash.
"""

import asyncio

from jevbench.clients.jev import JevClient
from jevbench.engine.budget import Budget
from jevbench.engine.jev_runner import JevRunner
from jevbench.engine.run import log_decisions, new_run_id
from jevbench.engine.types import Decision, DecisionItem, QuestionSpec
from jevbench.logging.jsonl import JsonlLogger
from jevbench.roles.a2_filter.questions import SPEC as A2_SPEC
from jevbench.roles.a4_abstention.questions import SPEC as A4_SPEC
from jevbench.roles.blockB.freeze import frozen_ids
from jevbench.roles.blockB.subset import load_subset
from jevbench.settings import Settings, get_settings

ROLES = {"a2_filter": A2_SPEC, "a4_abstention": A4_SPEC}
NAMES = {"a2_filter": ("needed", "not_needed"), "a4_abstention": ("sufficient", "insufficient")}
VARIANTS = ("semantic", "neutral", "swapped", "reversed")
MODELS = {"typesafe/jev-1.14": None,
          "cloudflare/clef-flash": {"provider": {"order": ["Cloudflare"], "allow_fallbacks": False}}}
A2_QUERIES = 20
PRICE_PER_M = {"typesafe/jev-1.14": 0.042, "cloudflare/clef-flash": 0.038}


def variant_spec(role: str, variant: str) -> tuple[QuestionSpec, str]:
    """The Choice spec for one variant and the name of its positive option."""
    base = ROLES[role]
    criteria = base.criteria if isinstance(base.criteria, dict) else {}
    yes_text, no_text = str(criteria["true"]), str(criteria["false"])
    yes_name, no_name = NAMES[role]
    if variant == "semantic":
        options, positive = {yes_name: yes_text, no_name: no_text}, yes_name
    elif variant == "neutral":
        options, positive = {"A": yes_text, "B": no_text}, "A"
    elif variant == "swapped":
        options, positive = {no_name: yes_text, yes_name: no_text}, no_name
    elif variant == "reversed":
        options, positive = {no_name: no_text, yes_name: yes_text}, yes_name
    else:
        raise ValueError(variant)
    spec = QuestionSpec(name=f"{base.name}_{variant}", type="choice", version="t3-v1",
                        instructions=base.instructions + " Choose the option whose description fits.",
                        criteria=options)
    return spec, positive


async def items_for(role: str, settings: Settings) -> list[DecisionItem]:
    items = await load_subset(role, "test", settings=settings)
    if role == "a2_filter":
        keep = set((frozen_ids(role, settings) or [])[:A2_QUERIES])
        items = [item for item in items if item.meta.get("query_id") in keep]
    return items


def _estimate(items: list[DecisionItem]) -> float:
    chars = sum(len(str(item.state)) for item in items) + 400 * len(items)
    return chars / 4 / 1e6 * max(PRICE_PER_M.values()) * len(VARIANTS) * len(MODELS)


def positive_probability(decision: Decision, positive: str) -> float | None:
    if not decision.valid or not decision.probabilities:
        return None
    return float(decision.probabilities.get(positive, 0.0))


async def run(settings: Settings | None = None) -> str:
    settings = settings or get_settings()
    budget = Budget(settings=settings, prefix="b_")
    logger = JsonlLogger(new_run_id("b_t3_labels", "test"), settings)
    async with JevClient(settings) as client:
        runner = JevRunner(client, concurrency=16)
        for role in ROLES:
            items = await items_for(role, settings)
            budget.check(_estimate(items))
            for variant in VARIANTS:
                spec, positive = variant_spec(role, variant)
                for model, extra in MODELS.items():
                    decisions = await runner.run(spec, items, model, extra=extra)
                    for decision in decisions:
                        decision.meta["t3_positive_option"] = positive
                        decision.meta["t3_p_positive"] = positive_probability(decision, positive)
                    log_decisions(decisions, items, spec, logger, role, variant=f"T3-{variant}",
                                  test_block="B",
                                  request_params={"variant": f"T3-{variant}", "positive_option": positive})
    return logger.path.parent.name


def main() -> None:
    print(asyncio.run(run()))


if __name__ == "__main__":
    main()
