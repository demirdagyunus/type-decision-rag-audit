"""Run A1: score every candidate with Jev (and optionally LLMs) and report ranking quality.

The first-stage order is always included as a baseline, so the report shows what
reranking adds over retrieval alone.
"""

import asyncio

from jevbench.clients.jev import JevClient
from jevbench.clients.openrouter_chat import OpenRouterChatClient
from jevbench.config import role_config
from jevbench.data.sampling import split_dev_test
from jevbench.engine.jev_runner import JevRunner
from jevbench.engine.llm_runner import LLMRunner
from jevbench.engine.run import log_decisions, new_run_id, warmup
from jevbench.logging.jsonl import JsonlLogger
from jevbench.retrieval.candidates import build_candidates, load_candidates
from jevbench.roles.a1_rerank.items import to_items
from jevbench.roles.a1_rerank.metrics import score
from jevbench.roles.a1_rerank.questions import SPEC
from jevbench.settings import get_settings

ROLE = "a1_rerank"


def _examples(dataset: str, retriever: str, split: str, limit: int | None):
    cfg = role_config(ROLE)
    entry = next(item for item in cfg["datasets"] if item["name"] == dataset)
    examples = load_candidates(dataset, retriever)
    dev, test = split_dev_test(examples, entry["dev"], entry["test"], seed=cfg["seed"],
                               stratum_of=lambda ex: ex.query.query_id)
    chosen = dev if split == "dev" else test
    return chosen[:limit] if limit else chosen


async def run_a1(
    dataset: str = "scifact",
    retriever: str = "bm25",
    split: str = "test",
    models: list[str] | None = None,
    llm_models: list[tuple[str, str | None, str | None]] | None = None,
    limit: int | None = None,
) -> str:
    cfg = role_config(ROLE)
    settings = get_settings()
    build_candidates(dataset, retriever, k=cfg["top_k"], settings=settings)
    examples = _examples(dataset, retriever, split, limit)
    items = to_items(examples)

    run_id = new_run_id(ROLE, f"{dataset}-{retriever}-{split}")
    logger = JsonlLogger(run_id, settings)
    models = models or [settings.jev_model]

    async with JevClient(settings) as client:
        runner = JevRunner(client, concurrency=cfg["concurrency"])
        for model in models:
            await warmup(runner, SPEC, items, cfg["warmup_calls"], model=model)
            decisions = await runner.run(SPEC, items, model)
            log_decisions(decisions, items, SPEC, logger, ROLE, request_params={"backend": settings.jev_backend})

    if llm_models:
        async with OpenRouterChatClient(settings) as client:
            runner = LLMRunner(client, concurrency=cfg["concurrency"])
            for model, provider, quantization in llm_models:
                await warmup(runner, SPEC, items, cfg["warmup_calls"], model=model)
                decisions = await runner.run(SPEC, items, model, provider, quantization)
                log_decisions(decisions, items, SPEC, logger, ROLE,
                              request_params={"provider": provider, "quantization": quantization})

    _log_first_stage(logger, items, dataset)
    return run_id


def _log_first_stage(logger: JsonlLogger, items, dataset: str) -> None:
    """The retrieval order as a baseline: higher rank means lower score, so no API call."""
    from jevbench.logging.schema import CallLog

    for item in items:
        logger.write(CallLog(
            run_id=logger.path.parent.name, role=ROLE, example_id=item.example_id,
            dataset=dataset, stratum=item.stratum, model_requested="first-stage",
            decision="rank", probabilities=None, prob_method="local", valid_output=True,
            gold_label=item.gold,
            meta={**item.meta, "score": -float(item.meta["first_stage_rank"])},
        ))


def main() -> None:
    run_id = asyncio.run(run_a1())
    print(run_id)
    for result in score(JsonlLogger(run_id).read()):
        print(result.model, result.retriever, result.ranking, f"${result.cost_usd_per_query:.5f}/query")
