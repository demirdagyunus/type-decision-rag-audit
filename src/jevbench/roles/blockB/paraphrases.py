"""Wording and option-order sensitivity.

Each item is decided once per paraphrase of the question and once per permutation of
the option order. The report measures how often the decision changes.
"""

from jevbench.clients.jev import JevClient
from jevbench.clients.openrouter_chat import OpenRouterChatClient
from jevbench.engine.budget import Budget, block_b_config
from jevbench.engine.jev_runner import JevRunner
from jevbench.engine.llm_runner import LLMRunner
from jevbench.engine.run import log_decisions, new_run_id
from jevbench.logging.jsonl import JsonlLogger
from jevbench.roles.blockB.estimate import project
from jevbench.roles.blockB.repeat import _once, _targets
from jevbench.roles.blockB.specs import paraphrased_specs, permuted_specs
from jevbench.roles.blockB.subset import load_subset
from jevbench.settings import Settings, get_settings


async def run_paraphrases(role: str, split: str = "test", models: list[str] | None = None,
                          source_dir: str = "", settings: Settings | None = None) -> str:
    cfg = block_b_config()
    settings = settings or get_settings()
    budget = Budget(settings=settings)
    items = await load_subset(role, split, source_dir=_path(source_dir), settings=settings)
    items = items[:cfg["robustness_items"]]
    specs = [(spec, "paraphrase", spec.version) for spec in paraphrased_specs(role)]
    specs += [(spec, "permutation", spec.version) for spec in permuted_specs(role)]

    run_id = new_run_id(f"b_{role}-paraphrase", split)
    logger = JsonlLogger(run_id, settings)

    async with OpenRouterChatClient(settings) as chat, JevClient(settings) as jev:
        llm, jev_runner = LLMRunner(chat, cfg["concurrency"]), JevRunner(jev, cfg["concurrency"])
        for model in models or _targets(cfg):
            projection = project(role, model, "V1", items)
            budget.check(projection.cost_usd * len(specs))
            for spec, kind, version in specs:
                decisions = await _once(llm, jev_runner, spec, items, model, cfg, f"{kind}-{version}")
                for decision in decisions:
                    decision.meta[kind] = version
                log_decisions(decisions, items, spec, logger, role, variant="V1", test_block="B",
                              request_params={kind: version})
    return run_id


def _path(source_dir: str):
    from pathlib import Path

    return Path(source_dir) if source_dir else None


def variant_count(role: str) -> int:
    return len(paraphrased_specs(role)) + len(permuted_specs(role))
