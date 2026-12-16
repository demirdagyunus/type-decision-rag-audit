"""Run the frontier judge for A6.

Jev's side of A6 is not re-run: the A2 and A5 logs already contain its judgments. This
module adds the frontier LLM judgments on the same items so the two can be compared.
Claude does not return logprobs, so the frontier entry in models.yaml uses prob_method
"m2": `m2_samples` calls per item, scored by the label frequencies. Requests go through
the pinned capabilities, so parameters the provider rejects are never sent.
"""

from pathlib import Path

from jevbench.clients.capabilities import caps_for
from jevbench.clients.openrouter_chat import OpenRouterChatClient
from jevbench.config import models_config, role_config
from jevbench.engine.llm_runner import M2_SAMPLES, LLMRunner
from jevbench.engine.run import log_decisions, new_run_id, warmup
from jevbench.engine.types import DecisionItem, QuestionSpec
from jevbench.logging.jsonl import JsonlLogger
from jevbench.retrieval.candidates import build_candidates
from jevbench.roles.a1_rerank.run import _examples
from jevbench.roles.a2_filter.run import load_split as load_hotpot_split
from jevbench.roles.a5_groundedness.run import load_split as load_ragtruth_split
from jevbench.roles.a6_judge.items import faithfulness_items, graded_relevance_items, relevance_items
from jevbench.roles.a6_judge.questions import FRONTIER_FAITHFULNESS, FRONTIER_RELEVANCE
from jevbench.settings import get_settings

ROLE = "a6_judge"


def frontier_model() -> str:
    return str(models_config()["llms"]["frontier"][0]["id"])


def frontier_prob_method() -> str:
    return str(models_config()["llms"]["frontier"][0].get("prob_method", "m1"))


def load_items(
    task: str, split: str, limit: int | None, source_dir: Path | None, retriever: str,
) -> tuple[list[DecisionItem], QuestionSpec]:
    cfg = role_config(ROLE)
    if task == "relevance":
        cap = limit if limit is not None else cfg["relevance_queries"]
        return relevance_items(load_hotpot_split(split, cap)), FRONTIER_RELEVANCE
    if task == "graded":
        dataset = str(cfg["graded_dataset"])
        build_candidates(dataset, retriever, k=50)
        examples = _examples(dataset, retriever, split, limit)
        return graded_relevance_items(examples), FRONTIER_RELEVANCE
    if task == "faithfulness":
        if source_dir is None:
            raise ValueError("faithfulness needs the RAGTruth directory")
        cap = limit if limit is not None else cfg["faithfulness_answers"]
        return faithfulness_items(load_ragtruth_split(source_dir, split, cap)), FRONTIER_FAITHFULNESS
    raise ValueError(f"unknown a6 task {task!r}")


async def run_frontier_judge(
    items: list[DecisionItem],
    spec: QuestionSpec,
    model: str,
    task: str,
    provider: str | None = None,
    prob_method: str = "m1",
) -> str:
    cfg = role_config(ROLE)
    settings = get_settings()
    caps = caps_for(model)
    logprobs = prob_method == "m1" and caps.allows("logprobs")
    samples = int(cfg.get("m2_samples", M2_SAMPLES))

    async with OpenRouterChatClient(settings) as client:
        runner = LLMRunner(client, concurrency=cfg["concurrency"])
        probe = await runner.run(spec, items[:1], model, caps=caps, logprobs=logprobs, prob_method="m1")
        call = probe[0].call
        if call is None or call.status != 200:
            raise RuntimeError(
                f"{model} rejected the first A6 request: "
                f"{call.status if call else '-'} {call.error_message if call else ''}"
            )
        run_id = new_run_id(f"{ROLE}-{task}", model)
        logger = JsonlLogger(run_id, settings)
        await warmup(runner, spec, items, cfg["warmup_calls"], model=model, caps=caps,
                     prob_method="m1", logprobs=logprobs)
        # Without temperature the m2 body equals the warmup body, so an unsalted run
        # would read every sample from the warmup's cache entry.
        decisions = await runner.run(
            spec, items, model, provider=provider, caps=caps, prob_method=prob_method,
            logprobs=logprobs, m2_samples=samples, salt=f"{ROLE}-{task}",
        )
        variant = "V4" if prob_method == "m2" else "V1"
        log_decisions(
            decisions, items, spec, logger, ROLE, variant=variant,
            request_params={"task": task, "prob_method": prob_method},
        )
    return run_id


async def run_a6(
    task: str,
    split: str = "test",
    limit: int | None = None,
    source_dir: Path | None = None,
    retriever: str = "bm25",
    model: str | None = None,
    prob_method: str | None = None,
) -> str:
    items, spec = load_items(task, split, limit, source_dir, retriever)
    method = prob_method or frontier_prob_method()
    return await run_frontier_judge(items, spec, model or frontier_model(), task, prob_method=method)
