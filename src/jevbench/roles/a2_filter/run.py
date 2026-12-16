"""Run A2 over HotpotQA distractor passages."""

import asyncio

from jevbench.clients.jev import JevClient
from jevbench.config import role_config
from jevbench.data.hotpotqa import load_hotpotqa
from jevbench.data.sampling import split_dev_test
from jevbench.engine.jev_runner import JevRunner
from jevbench.engine.run import log_decisions, new_run_id, warmup
from jevbench.logging.jsonl import JsonlLogger
from jevbench.roles.a2_filter.items import to_items
from jevbench.roles.a2_filter.metrics import score
from jevbench.roles.a2_filter.questions import SPEC
from jevbench.settings import get_settings

ROLE = "a2_filter"


def load_split(split: str, limit: int | None = None):
    cfg = role_config(ROLE)
    examples = load_hotpotqa("validation")
    dev, test = split_dev_test(examples, cfg["dev_size"], cfg["test_size"], seed=cfg["seed"],
                               stratum_of=lambda ex: ex.stratum)
    chosen = dev if split == "dev" else test
    return chosen[:limit] if limit else chosen


async def run_a2(split: str = "test", models: list[str] | None = None, limit: int | None = None) -> str:
    cfg = role_config(ROLE)
    settings = get_settings()
    items = to_items(load_split(split, limit))

    run_id = new_run_id(ROLE, split)
    logger = JsonlLogger(run_id, settings)
    async with JevClient(settings) as client:
        runner = JevRunner(client, concurrency=cfg["concurrency"])
        for model in models or [settings.jev_model]:
            await warmup(runner, SPEC, items, cfg["warmup_calls"], model=model)
            decisions = await runner.run(SPEC, items, model)
            log_decisions(decisions, items, SPEC, logger, ROLE,
                          request_params={"backend": settings.jev_backend})
    return run_id


def main() -> None:
    run_id = asyncio.run(run_a2())
    print(run_id)
    for result in score(JsonlLogger(run_id).read()):
        print(result.model, result.threshold, f"F1={result.scores.f1:.3f}",
              f"gold_kept={result.gold_fully_kept_rate:.3f}", f"tokens_dropped={result.token_reduction:.3f}")
