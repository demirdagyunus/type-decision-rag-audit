"""Command line entry point.

    jevbench smoke                      # one live Jev call, checks the setup
    jevbench candidates scifact         # build BM25 and dense candidate pools
    jevbench run a1 --dataset scifact --limit 20
    jevbench report <run_id>
"""

import asyncio

import typer

from jevbench.analysis.report import write_report
from jevbench.clients.jev import JevClient
from jevbench.engine.run import log_decisions, new_run_id
from jevbench.engine.types import DecisionItem
from jevbench.logging.jsonl import JsonlLogger
from jevbench.roles.a3_routing.questions import NEEDS_RETRIEVAL
from jevbench.settings import get_settings

app = typer.Typer(add_completion=False, no_args_is_help=True)


@app.command()
def smoke(model: str = "") -> None:
    """Send one decision to Jev and print the model, provider and cost."""
    settings = get_settings()
    model = model or settings.jev_model

    async def go() -> None:
        async with JevClient(settings) as client:
            result = await client.decide(
                model,
                state={"ticket": "I was charged twice for my subscription."},
                questions={NEEDS_RETRIEVAL.name: {
                    "type": "noul",
                    "instructions": "Is the customer asking for money back?",
                }},
            )
        if not result.ok:
            typer.echo(f"call failed: {result.status} {result.error_type} {result.error_message}")
            raise typer.Exit(code=1)
        usage = result.body.get("usage", {})
        typer.echo(f"model returned : {result.body.get('model')}")
        typer.echo(f"provider       : {result.body.get('provider', '—')}")
        typer.echo(f"answers        : {result.body.get('answers')}")
        typer.echo(f"usage          : {usage}")
        typer.echo(f"latency        : {result.latency_ms:.0f} ms")

        from jevbench.engine.parsing import parse_jev

        run_id = new_run_id("smoke", model)
        item = DecisionItem(example_id="smoke", dataset="smoke", state={}, gold=None)
        decision = parse_jev(NEEDS_RETRIEVAL, result, "smoke", model, answer_key=NEEDS_RETRIEVAL.name)
        decision.example_id = "smoke"
        log_decisions([decision], [item], NEEDS_RETRIEVAL, JsonlLogger(run_id, settings), "smoke")
        typer.echo(f"logged to      : runs/{run_id}/calls.jsonl")

    asyncio.run(go())


@app.command()
def candidates(dataset: str, retriever: str = "both", k: int = 50) -> None:
    """Build and cache the first-stage candidate pool for a BEIR dataset."""
    from jevbench.retrieval.candidates import build_candidates

    retrievers = ["bm25", "dense"] if retriever == "both" else [retriever]
    for name in retrievers:
        path = build_candidates(dataset, name, k=k)
        typer.echo(f"{name}: {path}")


@app.command()
def run(
    role: str = typer.Argument(..., help="a1, a2, a3a, a3b, a4, a5 or a6"),
    dataset: str = "scifact",
    retriever: str = "bm25",
    split: str = "dev",
    limit: int = typer.Option(0, help="Cap the number of examples; 0 means the full split."),
    source_dir: str = typer.Option("", help="RAGTruth directory, required for a5 and a6 faithfulness."),
    task: str = typer.Option("relevance", help="A6 only: relevance, graded or faithfulness."),
) -> None:
    """Run one role and write its JSONL log."""
    cap = limit or None

    async def go() -> str:
        if role == "a1":
            from jevbench.roles.a1_rerank.run import run_a1
            return await run_a1(dataset=dataset, retriever=retriever, split=split, limit=cap)
        if role == "a2":
            from jevbench.roles.a2_filter.run import run_a2
            return await run_a2(split=split, limit=cap)
        if role == "a3a":
            from jevbench.roles.a3_routing.run import run_a3a
            return await run_a3a(split=split, limit=cap)
        if role == "a3b":
            from jevbench.roles.a3_routing.run import run_a3b
            return await run_a3b(split=split, limit=cap)
        if role == "a4":
            from jevbench.roles.a4_abstention.run import run_a4
            return await run_a4(split=split, limit=cap)
        if role == "a5":
            from pathlib import Path

            from jevbench.roles.a5_groundedness.run import run_a5
            if not source_dir:
                raise typer.BadParameter("a5 needs --source-dir pointing at the RAGTruth files")
            return await run_a5(Path(source_dir), split=split, limit=cap)
        if role == "a6":
            from pathlib import Path

            from jevbench.roles.a6_judge.run import run_a6
            return await run_a6(
                task=task, split=split, limit=cap, retriever=retriever,
                source_dir=Path(source_dir) if source_dir else None,
            )
        raise typer.BadParameter(f"unknown role {role!r}")

    run_id = asyncio.run(go())
    summary = write_report(run_id)
    typer.echo(f"run    : {run_id}")
    typer.echo(f"report : {summary}")


@app.command()
def report(run_id: str) -> None:
    """Regenerate the Markdown summary for an existing run."""
    summary = write_report(run_id)
    typer.echo(summary)


@app.command("a6-report")
def a6_report() -> None:
    """Compare the frontier judge with Jev's Block A judgments on the same items."""
    from jevbench.analysis.a6 import write_a6_report

    typer.echo(write_a6_report())


@app.command("probe-models")
def probe_models() -> None:
    """Pin one provider per Block B model and record the parameters it supports."""
    from jevbench.clients.capabilities import probe

    for model, caps in probe().items():
        flags = ", ".join(name for name, ok in caps.supports.items() if ok)
        typer.echo(f"{model}: {caps.provider} ({caps.quantization}), ${caps.price_in_per_m:.3f}/M in [{flags}]")


@app.command("probe-call")
def probe_call(model: str) -> None:
    """Send one chat completion the way a decision call would, and print the status and error."""
    from jevbench.clients.capabilities import caps_for
    from jevbench.clients.openrouter_chat import OpenRouterChatClient
    from jevbench.engine.llm_runner import LLMRunner
    from jevbench.engine.prompts import json_schema_for, messages_for
    from jevbench.engine.types import QuestionSpec

    spec = QuestionSpec(
        name="probe", type="noul", instructions="Is `text` a question?",
        criteria={"true": "It asks for information.", "false": "It does not."},
    )
    caps = caps_for(model)

    async def go() -> None:
        async with OpenRouterChatClient() as client:
            runner = LLMRunner(client, concurrency=1)
            body = runner._body(
                spec, messages_for(spec, {"text": "What is 2 + 2?"}), json_schema_for(spec),
                model, caps, None, None, "V1", logprobs=caps.allows("logprobs"),
            )
            result = await client.complete(body, salt="probe-call")
        typer.echo(f"status    : {result.status} {result.error_type}")
        typer.echo(f"mode      : {caps.reasoning_mode or 'enabled_false'}")
        typer.echo(f"reasoning : {body.get('reasoning')}")
        typer.echo(f"provider  : {body.get('provider')}")
        typer.echo(result.error_message or result.body)

    asyncio.run(go())


blockb = typer.Typer(help="Block B: Jev against the LLM pool.")
app.add_typer(blockb, name="b")


@blockb.command()
def estimate(source_dir: str = "") -> None:
    """Project the cost of the full Block B matrix without calling any model."""
    from jevbench.roles.blockB.estimate import project_plan
    from jevbench.roles.blockB.subset import ROLES, load_subset

    async def go() -> float:
        items = {}
        for role in ROLES:
            items[role] = await load_subset(role, "test", source_dir=_as_path(source_dir))
        projections = project_plan(items)
        total = 0.0
        for projection in projections:
            total += projection.cost_usd
            typer.echo(f"{projection.role:<16} {projection.model:<42} {projection.variant} "
                       f"{projection.decisions:>6} dec  ${projection.cost_usd:.3f}")
        return total

    typer.echo(f"projected total: ${asyncio.run(go()):.2f}")


@blockb.command("freeze-subset")
def freeze_subset(total: int = 100, force: bool = False) -> None:
    """Keep the logged A1/A2 queries and draw the rest up to `total`; write data/subsets/blockB_test.json."""
    from jevbench.roles.blockB.freeze import freeze

    out = freeze(total=total, force=force)
    for role in ("a1_rerank", "a2_filter"):
        info = out[role]
        typer.echo(f"{role}: {info['anchor_count']} kept + {len(info['query_ids']) - info['anchor_count']} new "
                   f"(pool {info['eligible_pool']}, {info['excluded_dev_queries']} dev queries excluded)")


@blockb.command()
def tune(source_dir: str = "") -> None:
    """Pick a prompt style per model family on the dev subset."""
    from jevbench.roles.blockB.tune import run_tuning

    selection = asyncio.run(run_tuning(source_dir))
    for family, style in selection.items():
        typer.echo(f"{family}: {style}")


@blockb.command("run")
def run_b(
    role: str = typer.Argument(..., help="a1_rerank, a2_filter, a3a, a3b, a4_abstention or a5_groundedness"),
    split: str = "test",
    models: str = typer.Option("", help="Comma-separated model ids; default is the whole pool."),
    variants: str = typer.Option("", help="Comma-separated variants, e.g. V1,V2."),
    source_dir: str = typer.Option("", help="RAGTruth directory, required for a5."),
) -> None:
    """Run one role across the model pool."""
    from jevbench.roles.blockB.run import run_block_b

    run_id = asyncio.run(run_block_b(
        role, split=split, source_dir=source_dir,
        models=[m for m in models.split(",") if m] or None,
        variants=[v for v in variants.split(",") if v] or None,
    ))
    typer.echo(f"run: {run_id}")


@blockb.command("retry-invalid")
def retry_invalid_b(role: str, split: str = "test", models: str = "", source_dir: str = "") -> None:
    """Re-ask each invalid V1 LLM decision once; logged as variant V1-retry."""
    from jevbench.roles.blockB.run import retry_invalid

    chosen = [m.strip() for m in models.split(",") if m.strip()] or None
    summary = asyncio.run(retry_invalid(role, split, chosen, source_dir))
    for model, (asked, valid) in summary.items():
        typer.echo(f"{model}: {asked} retried, {valid} now valid")


@blockb.command("repeat")
def repeat_b(role: str, split: str = "test", source_dir: str = "") -> None:
    """Repeat 50 items per model to measure decision stability."""
    from jevbench.roles.blockB.repeat import run_repeats

    typer.echo(f"run: {asyncio.run(run_repeats(role, split, source_dir=source_dir))}")


@blockb.command("paraphrase")
def paraphrase_b(role: str, split: str = "test", source_dir: str = "") -> None:
    """Rephrase and reorder the question to measure wording sensitivity."""
    from jevbench.roles.blockB.paraphrases import run_paraphrases

    typer.echo(f"run: {asyncio.run(run_paraphrases(role, split, source_dir=source_dir))}")


@blockb.command("report")
def report_b() -> None:
    """Build the Block B report and Pareto charts from the logs."""
    from jevbench.analysis.blockB import write_block_b_report

    typer.echo(write_block_b_report())


blockc = typer.Typer(help="Block C: end-to-end RAG cost.")
app.add_typer(blockc, name="c")


@blockc.command("estimate")
def estimate_c() -> None:
    """Project Block C spend without calling a model."""
    from jevbench.engine.budget import block_c_config
    from jevbench.roles.blockC.estimate import project_plan
    from jevbench.roles.blockC.queries import load_block_c_examples

    cfg = block_c_config()
    projected = project_plan(load_block_c_examples(cfg))
    for row in projected.rows:
        typer.echo(f"{row.pipeline:<4} {row.generator:<8} {row.calls:>5} calls  ${row.cost_usd:.3f}")
    typer.echo(
        f"new API spend: ${projected.new_spend_usd:.2f} "
        f"(cap ${float(cfg['budget_usd']):.2f}); attributed ${projected.attributed_usd:.2f}"
    )


@blockc.command("calibrate")
def calibrate_c() -> None:
    """Choose the rerank combine rule and the routing threshold on the A2 dev split."""
    from jevbench.engine.budget import BudgetExceeded
    from jevbench.roles.blockC.calibrate import run_calibration

    try:
        typer.echo(asyncio.run(run_calibration()))
    except BudgetExceeded as exc:
        typer.echo(str(exc))
        raise typer.Exit(code=1) from exc


@blockc.command("calibrate-suite")
def calibrate_suite_c(dataset: str = typer.Argument(..., help="hotpotqa or 2wiki")) -> None:
    """Choose top-k, filter, abstain and routing for one expansion dataset on its dev split."""
    from jevbench.engine.budget import BudgetExceeded
    from jevbench.roles.blockC.calibrate import run_suite_calibration

    try:
        typer.echo(asyncio.run(run_suite_calibration(dataset)))
    except BudgetExceeded as exc:
        typer.echo(str(exc))
        raise typer.Exit(code=1) from exc


@blockc.command("evidence")
def evidence_c(dataset: str = typer.Argument(..., help="hotpotqa or 2wiki")) -> None:
    """Controlled evidence-loss experiment: top-k × filter × prompt, plus gold reinsertion."""
    from jevbench.engine.budget import BudgetExceeded
    from jevbench.roles.blockC.evidence import run_evidence

    try:
        typer.echo(asyncio.run(run_evidence(dataset)))
    except BudgetExceeded as exc:
        typer.echo(str(exc))
        raise typer.Exit(code=1) from exc


@blockc.command("run")
def run_c(
    pipelines: str = typer.Option("", help="Comma-separated names, for example P0,P3. Default is P0–P9."),
    generator: str = typer.Option("both", help="small, large or both."),
    dataset: str = typer.Option("", help="Expansion test set (hotpotqa or 2wiki); empty runs the original set."),
    abstain_v2: bool = typer.Option(False, help="Use the abstain threshold chosen by `c abstain-dev` "
                                                "and log under the a13 tag."),
    filter_v2: bool = typer.Option(False, help="Use the filter threshold chosen by `c filter-dev` "
                                               "and log under the f14 tag (a13f14 with --abstain-v2)."),
) -> None:
    """Run the pipeline matrix. Refuses to start when the projection crosses the cap."""
    from jevbench.engine.budget import BudgetExceeded
    from jevbench.roles.blockC.run import run_block_c

    names = [name for name in pipelines.split(",") if name] or None
    setting = dataset or "original"
    threshold, filter_threshold, tag = None, None, ""
    if abstain_v2:
        from jevbench.roles.blockC.abstain_v2 import chosen_threshold

        threshold, tag = chosen_threshold(setting), "a13"
        typer.echo(f"abstain threshold {threshold:g} (dev, pre-registered rule)")
    if filter_v2:
        from jevbench.roles.blockC.filter_v2 import chosen_threshold as filter_choice

        filter_threshold, tag = filter_choice(setting), tag + "f14"
        typer.echo(f"filter threshold {filter_threshold:g} (dev, pre-registered rule)")
    try:
        run_ids = asyncio.run(run_block_c(names, generator, dataset=dataset or None,
                                          abstain_threshold=threshold, tag=tag,
                                          filter_threshold=filter_threshold))
    except BudgetExceeded as exc:
        typer.echo(str(exc))
        raise typer.Exit(code=1) from exc
    for run_id in run_ids:
        typer.echo(f"run: {run_id}")


@blockc.command("abstain-dev")
def abstain_dev_c() -> None:
    """Roadmap 1.3: score the new dev sets and pick the abstain threshold by the pre-registered rule."""
    from jevbench.engine.budget import BudgetExceeded
    from jevbench.roles.blockC.abstain_v2 import run_dev

    try:
        typer.echo(asyncio.run(run_dev()))
    except BudgetExceeded as exc:
        typer.echo(str(exc))
        raise typer.Exit(code=1) from exc


@blockc.command("filter-prereg")
def filter_prereg_c(
    min_all_gold: float = typer.Option(0.95, help="Smallest share of answerable dev questions that "
                                                  "must keep every gold passage reaching the filter."),
) -> None:
    """Write the filter-threshold rule before looking at the dev scores. Refuses to overwrite."""
    from jevbench.roles.blockC.filter_v2 import write_prereg

    typer.echo(write_prereg(min_all_gold=min_all_gold))


@blockc.command("filter-dev")
def filter_dev_c() -> None:
    """Pick the filter threshold per setting from the logged dev scores (no API calls)."""
    from jevbench.roles.blockC.filter_v2 import select_dev

    typer.echo(select_dev())


@blockc.command("filter-offline")
def filter_offline_c() -> None:
    """Gold kept on the test sets at the old and the chosen filter threshold, from P4 logs (no API calls)."""
    from jevbench.roles.blockC.filter_v2 import offline_test

    typer.echo(offline_test())


@blockc.command("report")
def report_c(
    tag: str = typer.Option("", help="Also read tagged reruns, e.g. a13 or a13f14; writes report*_<tag>.md."),
) -> None:
    """Write the Block C matrix, savings and sensitivity tables."""
    from jevbench.analysis.blockC import write_block_c_report

    typer.echo(write_block_c_report(tag=tag))


blockd = typer.Typer(help="Block D: latency, load, batching and reliability.")
app.add_typer(blockd, name="d")


@blockd.command("estimate")
def estimate_d() -> None:
    """Project Block D spend without calling Jev."""
    from jevbench.engine.budget import block_d_config
    from jevbench.roles.blockD.estimate import project_block_d

    cfg = block_d_config()
    projected = project_block_d(cfg)
    typer.echo(f"projected API spend: ${projected:.2f} (cap ${float(cfg['budget_usd']):.2f})")


@blockd.command("run")
def run_d() -> None:
    """Run the serving measurements. Refuses to start when the projection crosses the cap."""
    from jevbench.engine.budget import BudgetExceeded
    from jevbench.roles.blockD.run import run_block_d

    try:
        typer.echo(f"run: {asyncio.run(run_block_d())}")
    except BudgetExceeded as exc:
        typer.echo(str(exc))
        raise typer.Exit(code=1) from exc


@blockd.command("report")
def report_d() -> None:
    """Write the Block D serving report from the logs."""
    from jevbench.analysis.blockD import write_block_d_report

    typer.echo(write_block_d_report())


blocke = typer.Typer(help="Block E: labeled application check.")
app.add_typer(blocke, name="e")


@blocke.command("estimate")
def estimate_e() -> None:
    """Project the robustness calls. Replay and the threshold sweep do not call a model."""
    from jevbench.engine.budget import block_e_config
    from jevbench.roles.blockE.estimate import project_block_e
    from jevbench.roles.blockE.gold import load_gold, robustness_slice

    cfg = block_e_config()
    chosen = robustness_slice(load_gold(), int(cfg["robustness_answerable"]), int(cfg["robustness_unanswerable"]))
    tokens = [sum(len(passage.text) for passage in ex.passages) // 4 + 80 for ex in chosen]
    projected = project_block_e(tokens, cfg)
    typer.echo(f"projected API spend: ${projected:.2f} (cap ${float(cfg['budget_usd']):.2f})")


@blocke.command("run")
def run_e() -> None:
    """Run the robustness probes. Refuses to start when the projection crosses the cap."""
    from jevbench.engine.budget import BudgetExceeded
    from jevbench.roles.blockE.run import run_block_e

    try:
        typer.echo(f"run: {asyncio.run(run_block_e())}")
    except BudgetExceeded as exc:
        typer.echo(str(exc))
        raise typer.Exit(code=1) from exc


@blocke.command("report")
def report_e() -> None:
    """Write the Block E report from the Block C logs and the robustness calls."""
    from jevbench.analysis.blockE import write_block_e_report

    typer.echo(write_block_e_report())


def _as_path(source_dir: str):
    from pathlib import Path

    return Path(source_dir) if source_dir else None


if __name__ == "__main__":
    app()
