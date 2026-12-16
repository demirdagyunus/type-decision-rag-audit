"""Block E run: robustness calls are the only new spend. Replay reads the Block C logs."""

import json
from typing import Any

from jevbench.clients.jev import JevClient
from jevbench.data.types import QAExample
from jevbench.engine.budget import Budget, block_e_config
from jevbench.engine.parsing import parse_jev
from jevbench.engine.run import new_run_id
from jevbench.engine.types import QuestionSpec
from jevbench.engine.usage import model_returned, provider_of, usage_of
from jevbench.logging.jsonl import JsonlLogger
from jevbench.logging.schema import CallLog
from jevbench.roles.blockE.estimate import project_block_e
from jevbench.roles.blockE.gold import load_gold, robustness_slice, stratum_of
from jevbench.roles.blockE.regression import regression_status
from jevbench.roles.blockE.robustness import CONDITIONS, choice_baseline, perturbed
from jevbench.settings import Settings, get_settings


def _row(result, decision, *, run_id: str, example: QAExample, condition: str, model: str) -> CallLog:
    input_tokens, output_tokens, cost = usage_of(result)
    probability = decision.positive_prob
    if probability is None and decision.probabilities:
        probability = decision.probabilities.get(decision.label or "")
    return CallLog(
        run_id=run_id, test_block="E", role="robustness", variant=condition,
        example_id=example.example_id, dataset=example.dataset, stratum=stratum_of(example),
        model_requested=model, model_returned=model_returned(result, model),
        provider_served=provider_of(result), decision=decision.label, probabilities=decision.probabilities,
        prob_method="jev", valid_output=decision.valid, input_tokens=input_tokens, output_tokens=output_tokens,
        cost_usd=cost, t_start=result.t_start, t_end=result.t_end, latency_ms=result.latency_ms,
        http_status=result.status, error_type=result.error_type, error_message=result.error_message,
        cached=result.cached, gold_label=bool(example.answerable),
        meta={
            "condition": condition, "question_id": example.example_id,
            "probability": probability, "stratum": stratum_of(example),
        },
    )


async def _call(client: JevClient, logger: JsonlLogger, model: str, example: QAExample,
                condition: str, spec: QuestionSpec, state: dict, use_cache: bool) -> CallLog:
    result = await client.decide(
        model, state, {spec.name: spec.jev_question()},
        salt="" if use_cache else f"e-{condition}-{example.example_id}",
        use_cache=use_cache,
    )
    decision = parse_jev(spec, result, example.example_id, model)
    row = _row(
        result, decision, run_id=logger.path.parent.name, example=example, condition=condition, model=model,
    )
    logger.write(row)
    return row


def _snapshot(rows: list[CallLog], model: str) -> dict[str, Any]:
    labels = {
        row.example_id: row.decision
        for row in rows if row.variant == "baseline" and row.valid_output
    }
    return {"model": model, "labels": labels}


def _arm_regression(
    settings: Settings, logger: JsonlLogger, rows: list[CallLog], model: str, limit: float,
) -> None:
    directory = settings.results_dir / "blockE"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "regression.json"
    current = _snapshot(rows, model)
    previous = json.loads(path.read_text()) if path.exists() else None
    status, rate = regression_status(current, previous, limit)
    if previous is None:
        path.write_text(json.dumps(current, indent=2) + "\n")
    logger.write(CallLog(
        run_id=logger.path.parent.name, test_block="E", role="regression", variant=status,
        example_id="regression", dataset="hotpotqa", model_requested=model, valid_output=True,
        prob_method="none", meta={"status": status, "change_rate": rate, "compared_to": previous is not None},
    ))


async def run_block_e(settings: Settings | None = None) -> str:
    cfg = block_e_config()
    settings = settings or get_settings()
    examples = robustness_slice(
        load_gold(), int(cfg["robustness_answerable"]), int(cfg["robustness_unanswerable"]),
    )
    tokens = [sum(len(passage.text) for passage in ex.passages) // 4 + 80 for ex in examples]
    projected = project_block_e(tokens, cfg)
    budget = Budget(cap_usd=float(cfg["budget_usd"]), settings=settings, prefix="e_", count_cached=False)
    budget.check(projected)
    print(
        f"block E projection: ${projected:.2f} on {len(examples)} questions "
        f"(cap ${float(cfg['budget_usd']):.2f})",
        flush=True,
    )
    existing = sorted(path for path in settings.runs_dir.glob("e_app-*/calls.jsonl") if path.stat().st_size)
    logger = JsonlLogger(existing[-1].parent.name if existing else new_run_id("e_app", "jev"), settings)
    done = {(row.example_id, row.variant) for row in logger.read() if row.role == "robustness"}
    model = cfg["jev"]["id"]
    async with JevClient(settings) as client:
        for example in examples:
            if (example.example_id, "choice") not in done:
                spec, state = choice_baseline(example)
                await _call(client, logger, model, example, "choice", spec, state, use_cache=False)
            for condition in CONDITIONS:
                if (example.example_id, condition) in done:
                    continue
                spec, state = perturbed(example, condition, int(cfg["long_tokens"]))
                cached = condition == "baseline"
                print(f"E3 {example.example_id[:18]} {condition}", flush=True)
                await _call(client, logger, model, example, condition, spec, state, use_cache=cached)
    logged = logger.read()
    if not any(row.role == "regression" for row in logged):
        _arm_regression(settings, logger, logged, model, float(cfg["regression_change_limit"]))
    print(f"block E spent ${budget.spent:.3f}", flush=True)
    return logger.path.parent.name
