"""Run A4 on SQuAD 2.0 and on the HotpotQA gold-removed ablation."""

from jevbench.clients.jev import JevClient
from jevbench.config import role_config
from jevbench.data.hotpotqa import load_hotpotqa
from jevbench.data.sampling import split_dev_test
from jevbench.data.squad_v2 import load_squad_v2
from jevbench.engine.jev_runner import JevRunner
from jevbench.engine.run import log_decisions, new_run_id, warmup
from jevbench.logging.jsonl import JsonlLogger
from jevbench.roles.a4_abstention.items import hotpot_ablation, to_items
from jevbench.roles.a4_abstention.questions import SPEC
from jevbench.settings import get_settings

ROLE = "a4_abstention"


def _balanced(examples, dev_size: int, test_size: int, seed: int, split: str):
    """Keep answerable and unanswerable examples in equal number."""
    dev, test = split_dev_test(examples, dev_size, test_size, seed=seed,
                               stratum_of=lambda ex: "unanswerable" if not ex.answerable else "answerable")
    return dev if split == "dev" else test


async def run_a4(split: str = "test", models: list[str] | None = None, limit: int | None = None) -> str:
    cfg = role_config(ROLE)
    settings = get_settings()

    squad = _balanced(load_squad_v2("validation"), cfg["dev_size"], cfg["test_size"], cfg["seed"], split)
    per_class = cfg["hotpot_ablation_per_class"]
    hotpot = load_hotpotqa("validation")
    hotpot_dev, hotpot_test = split_dev_test(hotpot, cfg["dev_size"] // 2, per_class, seed=cfg["seed"])
    hotpot_chosen = hotpot_ablation(hotpot_dev if split == "dev" else hotpot_test)

    datasets = {"squad_v2": squad, "hotpotqa_ablation": hotpot_chosen}
    run_id = new_run_id(ROLE, split)
    logger = JsonlLogger(run_id, settings)

    async with JevClient(settings) as client:
        runner = JevRunner(client, concurrency=cfg["concurrency"])
        for name, examples in datasets.items():
            chosen = examples[:limit] if limit else examples
            items = to_items(chosen)
            for model in models or [settings.jev_model]:
                await warmup(runner, SPEC, items, cfg["warmup_calls"], model=model)
                decisions = await runner.run(SPEC, items, model)
                log_decisions(decisions, items, SPEC, logger, ROLE,
                              request_params={"dataset": name, "backend": settings.jev_backend})
    return run_id
