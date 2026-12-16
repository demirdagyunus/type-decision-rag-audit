"""Run A3a (retrieval decision) and A3b (query type, with option-order permutation)."""

from jevbench.clients.jev import JevClient
from jevbench.config import role_config
from jevbench.data.hotpotqa import load_hotpotqa
from jevbench.data.nq_open import load_nq_open
from jevbench.data.sampling import split_dev_test
from jevbench.engine.jev_runner import JevRunner
from jevbench.engine.run import log_decisions, new_run_id, warmup
from jevbench.logging.jsonl import JsonlLogger
from jevbench.roles.a3_routing.closed_book import label_needs_retrieval
from jevbench.roles.a3_routing.items import permuted_spec, query_type_items, retrieval_items
from jevbench.roles.a3_routing.questions import NEEDS_RETRIEVAL, QUERY_TYPE
from jevbench.settings import get_settings

ROLE = "a3_routing"


async def run_a3a(split: str = "test", models: list[str] | None = None, limit: int | None = None) -> str:
    cfg = role_config(ROLE)
    settings = get_settings()
    examples = load_nq_open("validation")
    dev, test = split_dev_test(examples, cfg["dev_size"], cfg["test_size"], seed=cfg["seed"])
    chosen = (dev if split == "dev" else test)[:limit] if limit else (dev if split == "dev" else test)

    labels = await label_needs_retrieval(chosen, cfg["closed_book_model"], settings)
    items = retrieval_items(chosen, labels)

    run_id = new_run_id(f"{ROLE}-a3a", split)
    logger = JsonlLogger(run_id, settings)
    async with JevClient(settings) as client:
        runner = JevRunner(client, concurrency=cfg["concurrency"])
        for model in models or [settings.jev_model]:
            await warmup(runner, NEEDS_RETRIEVAL, items, cfg["warmup_calls"], model=model)
            decisions = await runner.run(NEEDS_RETRIEVAL, items, model)
            log_decisions(decisions, items, NEEDS_RETRIEVAL, logger, ROLE,
                          request_params={"subtask": "a3a", "closed_book_model": cfg["closed_book_model"]})
    return run_id


async def run_a3b(split: str = "test", models: list[str] | None = None, limit: int | None = None) -> str:
    cfg = role_config(ROLE)
    settings = get_settings()
    per_class = cfg["a3b_per_class"]
    simple = load_nq_open("validation")
    multi = load_hotpotqa("validation")
    simple_dev, simple_test = split_dev_test(simple, cfg["dev_size"] // 2, per_class, seed=cfg["seed"])
    multi_dev, multi_test = split_dev_test(multi, cfg["dev_size"] // 2, per_class, seed=cfg["seed"])
    chosen_simple = simple_dev if split == "dev" else simple_test
    chosen_multi = multi_dev if split == "dev" else multi_test
    if limit:
        chosen_simple, chosen_multi = chosen_simple[:limit], chosen_multi[:limit]

    run_id = new_run_id(f"{ROLE}-a3b", split)
    logger = JsonlLogger(run_id, settings)
    async with JevClient(settings) as client:
        runner = JevRunner(client, concurrency=cfg["concurrency"])
        for order in range(cfg["permutation_orders"]):
            spec = permuted_spec(QUERY_TYPE, order)
            items = [
                *query_type_items(chosen_simple, "simple", order),
                *query_type_items(chosen_multi, "multi_hop", order),
            ]
            for model in models or [settings.jev_model]:
                decisions = await runner.run(spec, items, model)
                log_decisions(decisions, items, spec, logger, ROLE,
                              request_params={"subtask": "a3b", "option_order": order})
    return run_id
