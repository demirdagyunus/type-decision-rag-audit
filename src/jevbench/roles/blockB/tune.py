"""Pick one prompt style per model family on the dev subset.

Three styles are run for the family's tuning model; the one with the highest accuracy is
frozen in results/blockB/prompt_selection.json and reused for every test run. Jev gets
the same budget: its first three question paraphrases are compared the same way.
"""

import json

from jevbench.clients.capabilities import caps_for
from jevbench.clients.jev import JevClient
from jevbench.clients.openrouter_chat import OpenRouterChatClient
from jevbench.engine.budget import Budget, block_b_config
from jevbench.engine.jev_runner import JevRunner
from jevbench.engine.llm_runner import LLMRunner
from jevbench.engine.prompts import PROMPT_STYLES
from jevbench.engine.run import log_decisions, new_run_id
from jevbench.engine.types import DecisionItem, QuestionSpec
from jevbench.logging.jsonl import JsonlLogger
from jevbench.roles.blockB.estimate import project
from jevbench.roles.blockB.specs import paraphrased_specs, spec_for
from jevbench.roles.blockB.subset import ROLES, load_subset
from jevbench.settings import Settings, get_settings

SELECTION_NAME = "prompt_selection.json"


def tuning_models(cfg: dict | None = None) -> list[dict]:
    cfg = cfg or block_b_config()
    return [entry for entry in cfg["models"] if entry.get("tune")]


def dev_items(items: list[DecisionItem], cfg: dict) -> list[DecisionItem]:
    count = max(1, round(len(items) * cfg["dev_fraction"]))
    return items[:count]


def _accuracy(decisions, items: list[DecisionItem]) -> float:
    gold = {item.example_id: item.gold for item in items}
    judged = [d for d in decisions if d.valid and gold.get(d.example_id) is not None]
    if not judged:
        return 0.0
    correct = sum(_matches(d.label, gold[d.example_id]) for d in judged)
    return correct / len(judged)


def _matches(label: str | None, gold) -> bool:
    if isinstance(gold, bool):
        return (label == "true") == gold
    return str(label) == str(gold)


def selection_path(settings: Settings):
    return settings.results_dir / "blockB" / SELECTION_NAME


def save_selection(selection: dict[str, str], settings: Settings) -> None:
    path = selection_path(settings)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(selection, indent=2))


async def run_tuning(source_dir: str = "", settings: Settings | None = None) -> dict[str, str]:
    cfg = block_b_config()
    settings = settings or get_settings()
    budget = Budget(settings=settings)
    run_id = new_run_id("b_tune", "dev")
    logger = JsonlLogger(run_id, settings)
    selection: dict[str, str] = {}

    async with OpenRouterChatClient(settings) as chat, JevClient(settings) as jev:
        llm, jev_runner = LLMRunner(chat, cfg["concurrency"]), JevRunner(jev, cfg["concurrency"])
        for entry in tuning_models(cfg):
            style = await _best_style(llm, entry, cfg, budget, logger, source_dir, settings)
            selection[entry["family"]] = style
        selection["jev"] = await _best_jev_wording(jev_runner, cfg, budget, logger, source_dir, settings)

    save_selection(selection, settings)
    return selection


async def _best_style(llm, entry, cfg, budget, logger, source_dir, settings) -> str:
    scores: dict[str, list[float]] = {style: [] for style in PROMPT_STYLES}
    caps = caps_for(entry["id"])
    for role in ROLES:
        spec = spec_for(role)
        items = dev_items(await load_subset(role, "dev", source_dir=_path(source_dir), settings=settings), cfg)
        budget.check(project(role, entry["id"], "V1", items, spec).cost_usd * len(PROMPT_STYLES))
        for style in PROMPT_STYLES:
            decisions = await llm.run(
                spec, items, entry["id"], caps=caps, variant="V1", style=style,
                prob_method="m1" if caps.allows("logprobs") else "argmax_only",
                logprobs=caps.allows("logprobs"),
            )
            for decision in decisions:
                decision.meta["style"] = style
            log_decisions(decisions, items, spec, logger, role, variant="V1", test_block="B",
                          request_params={"style": style, "tuning": True})
            scores[style].append(_accuracy(decisions, items))
    return max(scores, key=lambda style: sum(scores[style]) / len(scores[style]))


async def _best_jev_wording(jev_runner, cfg, budget, logger, source_dir, settings) -> str:
    """Jev's three candidate wordings, scored the same way as the LLM prompt styles."""
    scores: dict[str, list[float]] = {}
    model = cfg["jev"]["id"]
    for role in ROLES:
        items = dev_items(await load_subset(role, "dev", source_dir=_path(source_dir), settings=settings), cfg)
        candidates = paraphrased_specs(role)[:3]
        budget.check(project(role, model, "V1", items).cost_usd * len(candidates))
        for spec in candidates:
            decisions = await jev_runner.run(spec, items, model)
            log_decisions(decisions, items, spec, logger, role, variant="V1", test_block="B",
                          request_params={"wording": spec.version, "tuning": True})
            scores.setdefault(spec.version, []).append(_accuracy(decisions, items))
    return max(scores, key=lambda version: sum(scores[version]) / len(scores[version]))


def chosen_wording(role: str, settings: Settings | None = None) -> QuestionSpec:
    """The question wording tuning selected for Jev, or the base wording before tuning."""
    settings = settings or get_settings()
    path = selection_path(settings)
    base = spec_for(role)
    if not path.exists():
        return base
    version = json.loads(path.read_text()).get("jev")
    for spec in paraphrased_specs(role):
        if spec.version == version:
            return spec
    return base


def _path(source_dir: str):
    from pathlib import Path

    return Path(source_dir) if source_dir else None
