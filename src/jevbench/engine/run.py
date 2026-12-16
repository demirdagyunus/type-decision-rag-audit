"""Execute one role/model combination and persist a JSONL call log.

The log is the source of truth for every metric, so this layer writes one row per
decision with the full probability distribution, timing and cost. Fan-out requests share
one API call across several decisions; tokens and cost are attributed to the first
decision of the group and the rest record a zero so totals are not double counted.
"""

import time
from typing import Any

from jevbench.clients.base import CallResult
from jevbench.engine.types import Decision, DecisionItem, QuestionSpec
from jevbench.engine.usage import model_returned, provider_of, usage_of
from jevbench.logging.jsonl import JsonlLogger
from jevbench.logging.schema import CallLog


def _row(
    decision: Decision,
    item: DecisionItem,
    spec: QuestionSpec,
    run_id: str,
    role: str,
    variant: str,
    request_params: dict[str, Any],
    warmup: bool,
) -> CallLog:
    result: CallResult | None = decision.call
    input_tokens, output_tokens, cost = usage_of(result) if result else (0, 0, 0.0)
    return CallLog(
        run_id=run_id,
        role=role,
        variant=variant,
        example_id=decision.example_id,
        dataset=item.dataset,
        stratum=item.stratum,
        model_requested=decision.model,
        model_returned=model_returned(result, decision.model) if result else "",
        provider_served=provider_of(result) if result else "",
        request_params=request_params,
        question_spec_hash=spec.spec_hash(),
        decision=decision.label,
        probabilities=decision.probabilities,
        prob_method=decision.prob_method,  # type: ignore[arg-type]
        valid_output=decision.valid,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cost_usd=cost,
        t_start=result.t_start if result else 0.0,
        t_end=result.t_end if result else 0.0,
        latency_ms=result.latency_ms if result else 0.0,
        http_status=result.status if result else 0,
        error_type=result.error_type if result else "",
        error_message=(result.error_message[:1000] if result else ""),
        retries=result.retries if result else 0,
        gold_label=item.gold,
        warmup=warmup,
        cached=result.cached if result else False,
        meta={**item.meta, "score": decision.score, "positive_prob": decision.positive_prob,
              "confidence": decision.confidence, **decision.meta},
    )


def decision_logs(
    decisions: list[Decision],
    items: list[DecisionItem],
    spec: QuestionSpec,
    run_id: str,
    role: str,
    variant: str = "V1",
    request_params: dict[str, Any] | None = None,
    warmup: bool = False,
    test_block: str = "A",
) -> list[CallLog]:
    """One row per decision. Fan-out calls share a response, so tokens and cost stay on the first row."""
    params = request_params or {}
    rows: list[CallLog] = []
    seen_calls: set[int] = set()
    for decision, item in zip(decisions, items, strict=True):
        row = _row(decision, item, spec, run_id, role, variant, params, warmup)
        row.test_block = test_block
        call = decision.call
        if call is not None:
            identity = id(call)
            if identity in seen_calls:
                row.input_tokens = 0
                row.output_tokens = 0
                row.cost_usd = 0.0
            seen_calls.add(identity)
        rows.append(row)
    return rows


def log_decisions(
    decisions: list[Decision],
    items: list[DecisionItem],
    spec: QuestionSpec,
    logger: JsonlLogger,
    role: str,
    variant: str = "V1",
    request_params: dict[str, Any] | None = None,
    warmup: bool = False,
    test_block: str = "A",
) -> None:
    for row in decision_logs(
        decisions, items, spec, logger.path.parent.name, role, variant,
        request_params, warmup, test_block,
    ):
        logger.write(row)


async def warmup(runner: Any, spec: QuestionSpec, items: list[DecisionItem], count: int = 20,
                 **kwargs: Any) -> None:
    """Discard the first calls of a session so cold-start latency stays out of the metrics."""
    if count <= 0 or not items:
        return
    sample = [items[i % len(items)] for i in range(count)]
    await runner.run(spec, sample, **kwargs)


def new_run_id(role: str, model: str) -> str:
    stamp = time.strftime("%Y%m%d-%H%M%S")
    slug = model.replace("/", "-").replace("~", "")
    return f"{role}-{slug}-{stamp}"
