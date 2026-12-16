"""Run A5 over RAGTruth. Claims of one answer go out in a single fan-out request."""

from pathlib import Path

from jevbench.clients.jev import JevClient
from jevbench.config import role_config
from jevbench.data.ragtruth import load_ragtruth
from jevbench.data.sampling import split_dev_test
from jevbench.engine.jev_runner import JevRunner
from jevbench.engine.run import log_decisions, new_run_id, warmup
from jevbench.logging.jsonl import JsonlLogger
from jevbench.roles.a5_groundedness.items import to_items
from jevbench.roles.a5_groundedness.questions import SPEC
from jevbench.settings import Settings, get_settings

ROLE = "a5_groundedness"


def load_split(source_dir: Path, split: str, limit: int | None = None, settings: Settings | None = None):
    cfg = role_config(ROLE)
    examples = load_ragtruth(source_dir, split="test")
    dev, test = split_dev_test(
        examples, cfg["dev_size"], cfg["test_size"], seed=cfg["seed"],
        stratum_of=lambda ex: f"{ex.stratum}:{'hallucinated' if ex.hallucinated else 'clean'}",
    )
    chosen = dev if split == "dev" else test
    return chosen[:limit] if limit else chosen


async def run_a5(source_dir: Path, split: str = "test", models: list[str] | None = None,
                 limit: int | None = None) -> str:
    cfg = role_config(ROLE)
    settings = get_settings()
    items = to_items(load_split(source_dir, split, limit), fanout=cfg["fanout"])

    run_id = new_run_id(ROLE, split)
    logger = JsonlLogger(run_id, settings)
    async with JevClient(settings) as client:
        runner = JevRunner(client, concurrency=cfg["concurrency"])
        for model in models or [settings.jev_model]:
            await warmup(runner, SPEC, items, cfg["warmup_calls"], model=model)
            decisions = await runner.run(SPEC, items, model)
            log_decisions(decisions, items, SPEC, logger, ROLE,
                          request_params={"fanout": cfg["fanout"], "backend": settings.jev_backend})
    return run_id
