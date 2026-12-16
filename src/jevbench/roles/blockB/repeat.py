"""Consistency: the same items, several times, with the cache bypassed.

The flip rate is the share of items whose decision is not identical across repeats, and
the probability spread is the standard deviation of the reported probability per item.
"""

from jevbench.clients.capabilities import caps_for
from jevbench.clients.jev import JevClient
from jevbench.clients.openrouter_chat import OpenRouterChatClient
from jevbench.engine.budget import Budget, block_b_config
from jevbench.engine.jev_runner import JevRunner
from jevbench.engine.llm_runner import LLMRunner
from jevbench.engine.run import log_decisions, new_run_id
from jevbench.logging.jsonl import JsonlLogger
from jevbench.roles.blockB.estimate import project
from jevbench.roles.blockB.run import _style
from jevbench.roles.blockB.specs import spec_for
from jevbench.roles.blockB.subset import load_subset
from jevbench.settings import Settings, get_settings


def _targets(cfg: dict) -> list[str]:
    models = [entry["id"] for entry in cfg["models"] if entry.get("robustness", True)]
    if cfg["jev"].get("robustness", True):
        models.append(cfg["jev"]["id"])
    return models


async def run_repeats(role: str, split: str = "test", models: list[str] | None = None,
                      source_dir: str = "", settings: Settings | None = None) -> str:
    cfg = block_b_config()
    settings = settings or get_settings()
    budget = Budget(settings=settings)
    spec = spec_for(role)
    items = await load_subset(role, split, source_dir=_path(source_dir), settings=settings)
    items = items[:cfg["robustness_items"]]

    run_id = new_run_id(f"b_{role}-repeat", split)
    logger = JsonlLogger(run_id, settings)

    async with OpenRouterChatClient(settings) as chat, JevClient(settings) as jev:
        llm, jev_runner = LLMRunner(chat, cfg["concurrency"]), JevRunner(jev, cfg["concurrency"])
        for model in models or _targets(cfg):
            projection = project(role, model, "V1", items, spec)
            budget.check(projection.cost_usd * cfg["repeats"])
            for repeat in range(cfg["repeats"]):
                decisions = await _once(llm, jev_runner, spec, items, model, cfg, f"rep{repeat}")
                for decision in decisions:
                    decision.meta["repeat"] = repeat
                log_decisions(decisions, items, spec, logger, role, variant="V1", test_block="B",
                              request_params={"repeat": repeat})
    return run_id


async def _once(llm, jev_runner, spec, items, model, cfg, salt):
    if model == cfg["jev"]["id"]:
        return await jev_runner.run(spec, items, model, salt=salt)
    caps = caps_for(model)
    use_logprobs = caps.allows("logprobs")
    return await llm.run(
        spec, items, model, caps=caps, variant="V1", style=_style(model), salt=salt,
        prob_method="m1" if use_logprobs else "argmax_only", logprobs=use_logprobs,
    )


def _path(source_dir: str):
    from pathlib import Path

    return Path(source_dir) if source_dir else None
