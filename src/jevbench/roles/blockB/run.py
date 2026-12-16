"""Run one Block B role across the model pool and write a JSONL log.

Jev's V1 rows are copied from the Block A logs. Every other (model, variant) pair is
executed, guarded by the spend cap. One run id holds the whole role so the report can
read a single file per role.
"""

import asyncio

from jevbench.clients.capabilities import caps_for
from jevbench.clients.jev import JevClient
from jevbench.clients.openrouter_chat import OpenRouterChatClient
from jevbench.config import role_config
from jevbench.engine.budget import Budget, block_b_config
from jevbench.engine.jev_runner import JevRunner
from jevbench.engine.llm_runner import LLMRunner
from jevbench.engine.run import log_decisions, new_run_id, warmup
from jevbench.engine.types import DecisionItem, QuestionSpec
from jevbench.logging.jsonl import JsonlLogger
from jevbench.roles.blockB.estimate import project
from jevbench.roles.blockB.jev_reuse import reused_rows
from jevbench.roles.blockB.subset import decision_entries, is_decision_model, load_subset, model_entry
from jevbench.settings import Settings, get_settings

A_ROLE = {"a3a": "a3_routing", "a3b": "a3_routing"}


def _style(model: str) -> str | None:
    """The prompt style chosen for this model's family during tuning, if tuning ran."""
    import json

    from jevbench.roles.blockB.tune import selection_path

    path = selection_path(get_settings())
    if not path.exists():
        return None
    family = model_entry(model).get("family", "")
    return json.loads(path.read_text()).get(family)


async def _run_llm(runner: LLMRunner, spec: QuestionSpec, items: list[DecisionItem], model: str,
                   variant: str, cfg: dict, role: str) -> list:
    entry = model_entry(model)
    caps = caps_for(model)
    use_logprobs = entry["prob_method"] == "m1" and variant in ("V1", "V2")
    prob_method = "m2" if variant == "V4" else ("m1" if use_logprobs else "argmax_only")
    return await runner.run(
        spec, items, model, caps=caps, variant=variant, style=_style(model),
        prob_method=prob_method, logprobs=use_logprobs,
        batch_size=cfg["batch_size"].get(role, 20), m2_samples=cfg["m2_samples"],
    )


async def run_block_b(
    role: str,
    split: str = "test",
    models: list[str] | None = None,
    variants: list[str] | None = None,
    source_dir: str = "",
    settings: Settings | None = None,
) -> str:
    cfg = block_b_config()
    settings = settings or get_settings()
    budget = Budget(settings=settings)
    from jevbench.roles.blockB.tune import chosen_wording

    spec = chosen_wording(role, settings)

    jev_live = "V1" in cfg["jev"].get("variants", {})
    pool = ([cfg["jev"]["id"]] if cfg["jev"].get("variants") else []) + [entry["id"] for entry in cfg["models"]] \
        + [entry["id"] for entry in decision_entries(cfg)]
    chosen_models = models or pool
    logger = _logger(role, split, settings)

    full = await load_subset(role, split, source_dir=_source(source_dir), settings=settings)
    if split == "test" and not jev_live and not _logged(logger, cfg["jev"]["id"], "V1"):
        subset_cfg = cfg["subset"][role]
        reused = reused_rows(
            role, split, full, logger.path.parent.name, settings,
            dataset=subset_cfg.get("dataset"), retriever=subset_cfg.get("retriever"),
        )
        if not reused:
            raise FileNotFoundError(
                f"no Jev rows in the Block A logs match the {role} subset; "
                "the comparison would have no baseline"
            )
        for row in reused:
            logger.write(row)

    concurrency = role_config(A_ROLE.get(role, role)).get("concurrency", cfg["concurrency"])

    async with OpenRouterChatClient(settings) as chat, JevClient(settings) as jev:
        llm = LLMRunner(chat, concurrency=concurrency)
        jev_runner = JevRunner(jev, concurrency=concurrency)
        for model in chosen_models:
            entry = model_entry(model)
            for variant, fraction in entry.get("variants", {}).items():
                if variants and variant not in variants:
                    continue
                items = full if fraction >= 1 else _slice(full, fraction, cfg["seed"])
                # Only the items this model has no row for yet, so growing the subset adds
                # rows instead of re-running (and duplicating) the ones already logged.
                done = {row.example_id for row in _logged(logger, model, variant)}
                items = [item for item in items if item.example_id not in done]
                if not items:
                    continue
                projected = _observed_projection(logger, model, variant, items,
                                                 project(role, model, variant, items, spec).cost_usd)
                budget.check(projected)
                await _execute(llm, jev_runner, spec, items, model, variant, cfg, logger, role, budget,
                               projected)
    return logger.path.parent.name


async def _execute(llm, jev_runner, spec, items, model, variant, cfg, logger, role, budget, projected):
    if is_decision_model(model, cfg):
        extra = _provider_pin(model_entry(model))
        await warmup(jev_runner, spec, items, cfg["warmup_calls"], model=model, extra=extra)
        decisions = await jev_runner.run(spec, items, model, extra=extra)
    else:
        # Warmup stays on one V1 call. A V4 warmup would draw the full self-consistency
        # sample and was the largest unlogged cost in a run.
        await warmup(llm, spec, items, cfg["warmup_calls"], model=model, variant="V1",
                     prob_method="m1", logprobs=False, m2_samples=1)
        decisions = await _run_llm(llm, spec, items, model, variant, cfg, role)
    failed = sum(1 for d in decisions if d.call is not None and not getattr(d.call, "ok", True))
    if decisions and failed / len(decisions) > 0.2:
        # A transport failure is not a model answer; logged, it would count as done and
        # be skipped on the next run. Stop without writing so the cause can be fixed.
        raise RuntimeError(f"{model} {variant}: {failed}/{len(decisions)} calls failed at the HTTP level; "
                           "nothing logged")
    log_decisions(decisions, items, spec, logger, role, variant=variant, test_block="B",
                  request_params={"variant": variant,
                                  "fraction": model_entry(model).get("variants", {}).get(variant, 1)})
    from jevbench.engine.budget import exceeds_projection

    # Only this execution's rows: the projection covers `items`, not rows logged earlier.
    ids = {item.example_id for item in items}
    spent = sum(row.cost_usd for row in _logged(logger, model, variant) if row.example_id in ids)
    if exceeds_projection(spent, projected):
        from jevbench.engine.budget import BudgetExceeded

        raise BudgetExceeded(
            f"{model} {variant} spent ${spent:.4f}, past twice its ${projected:.4f} projection"
        )


def _observed_projection(logger: JsonlLogger, model: str, variant: str, items: list[DecisionItem],
                         formula: float) -> float:
    """The larger of the formula and this model's mean logged cost per row times the new items.

    The formula assumes 8 output tokens; Sonnet and Opus write 39-49, so for a model that
    already has rows in this role the logged cost is the better projection.
    """
    rows = [row for row in _logged(logger, model, variant) if row.cost_usd]
    if not rows:
        return formula
    return max(formula, sum(row.cost_usd for row in rows) / len(rows) * len(items))


def _provider_pin(entry: dict) -> dict | None:
    """Pin the endpoint of a Decisions API model so every row is served by one provider."""
    provider = entry.get("decisions_provider")
    if not provider:
        return None
    return {"provider": {"order": [provider], "allow_fallbacks": False}}


def _logger(role: str, split: str, settings: Settings) -> JsonlLogger:
    """Append to the newest run of this role, so a rerun continues instead of doubling the log."""
    existing = sorted(settings.runs_dir.glob(f"b_{role}-{split}-*"))
    if existing and (existing[-1] / "calls.jsonl").exists():
        return JsonlLogger(existing[-1].name, settings)
    return JsonlLogger(new_run_id(f"b_{role}", split), settings)


def _logged(logger: JsonlLogger, model: str, variant: str) -> list:
    return [
        row for row in logger.read()
        if row.model_requested == model and row.variant == variant and not row.warmup
    ]


def _slice(items: list[DecisionItem], fraction: float, seed: int) -> list[DecisionItem]:
    from jevbench.roles.blockB.subset import _take

    return _take(items, max(1, round(len(items) * fraction)), seed)


def _source(source_dir: str):
    from pathlib import Path

    return Path(source_dir) if source_dir else None


async def retry_invalid(role: str, split: str = "test", models: list[str] | None = None,
                        source_dir: str = "", settings: Settings | None = None) -> dict[str, tuple[int, int]]:
    """Ask every invalid V1 decision once more (roadmap 1.2) and log it as variant `V1-retry`.

    The V1 rows stay untouched, so the first-attempt invalid rate is still in the log; the
    report scores a model with its retry row wherever its V1 row is invalid. LLMs only: the
    Decisions API models answer through a fixed schema. Returns {model: (retried, now valid)}.
    """
    cfg = block_b_config()
    settings = settings or get_settings()
    budget = Budget(settings=settings)
    from jevbench.roles.blockB.tune import chosen_wording

    spec = chosen_wording(role, settings)
    logger = _logger(role, split, settings)
    full = {item.example_id: item for item in
            await load_subset(role, split, source_dir=_source(source_dir), settings=settings)}
    rows = [row for row in logger.read() if not row.warmup]
    chosen = models or [entry["id"] for entry in cfg["models"]]
    concurrency = role_config(A_ROLE.get(role, role)).get("concurrency", cfg["concurrency"])
    summary: dict[str, tuple[int, int]] = {}

    async with OpenRouterChatClient(settings) as chat:
        llm = LLMRunner(chat, concurrency=concurrency)
        for model in chosen:
            if is_decision_model(model, cfg):
                continue
            retried = {row.example_id for row in rows
                       if row.model_requested == model and row.variant == "V1-retry"}
            invalid = [full[row.example_id] for row in rows
                       if row.model_requested == model and row.variant == "V1" and not row.valid_output
                       and row.example_id in full and row.example_id not in retried]
            if not invalid:
                continue
            projection = project(role, model, "V1", invalid, spec)
            budget.check(projection.cost_usd)
            use_logprobs = model_entry(model)["prob_method"] == "m1"
            decisions = await llm.run(
                spec, invalid, model, caps=caps_for(model), variant="V1", style=_style(model),
                prob_method="m1" if use_logprobs else "argmax_only", logprobs=use_logprobs,
                salt="schema-retry-1",
            )
            log_decisions(decisions, invalid, spec, logger, role, variant="V1-retry", test_block="B",
                          request_params={"variant": "V1-retry", "retry_of": "V1"})
            summary[model] = (len(invalid), sum(1 for d in decisions if d.valid))
    return summary


def main() -> None:
    run_id = asyncio.run(run_block_b("a3b", split="dev"))
    print(run_id)
