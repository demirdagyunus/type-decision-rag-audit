"""Project Block C spend before any call.

Shared stages are charged once against the budget and once per pipeline in the
attributed column, which is what a pipeline costs to operate on its own. The
projection assumes nobody abstains, so it is an upper bound on generation.
"""

from dataclasses import dataclass, field

from jevbench.clients.capabilities import caps_for
from jevbench.data.types import Passage, QAExample
from jevbench.engine.budget import block_c_config
from jevbench.engine.prompts import messages_for
from jevbench.engine.types import QuestionSpec
from jevbench.roles.a1_rerank.questions import SPEC as RERANK_SPEC
from jevbench.roles.a2_filter.questions import SPEC as FILTER_SPEC
from jevbench.roles.a3_routing.questions import GENERATOR_TIER
from jevbench.roles.a4_abstention.questions import SPEC as ABSTAIN_SPEC
from jevbench.roles.a5_groundedness.questions import SPEC as JUDGE_SPEC
from jevbench.roles.blockC.pipelines import CORE, PipelineConfig, build_pipelines
from jevbench.roles.blockC.stages import answer_messages, context_payload

DECISION_OUTPUT_TOKENS = 8
JUDGE_CLAIMS = 2


@dataclass
class Projection:
    pipeline: str
    generator: str
    calls: int
    cost_usd: float


@dataclass
class CostEstimate:
    rows: list[Projection] = field(default_factory=list)
    new_spend_usd: float = 0.0

    @property
    def attributed_usd(self) -> float:
        return sum(row.cost_usd for row in self.rows)


def _tokens(spec: QuestionSpec, state: object) -> int:
    text = "".join(message["content"] for message in messages_for(spec, state))
    return max(1, len(text) // 4)


def _prices(model: str, cfg: dict) -> tuple[float, float]:
    if model == cfg["jev"]["id"]:
        return float(cfg["jev"]["price_in_per_m"]), 0.0
    if model == (cfg.get("open_decision") or {}).get("id"):
        return float(cfg["open_decision"]["price_in_per_m"]), 0.0
    caps = caps_for(model)
    return caps.price_in_per_m, caps.price_out_per_m


def _dollars(model: str, input_tokens: int, output_tokens: int, cfg: dict) -> float:
    price_in, price_out = _prices(model, cfg)
    return input_tokens / 1_000_000 * price_in + output_tokens / 1_000_000 * price_out


def _decision_model(kind: str, cfg: dict) -> str:
    if kind == "jev":
        return cfg["jev"]["id"]
    if kind == "open":
        return cfg["open_decision"]["id"]
    return cfg["decision_llm"]


def context_kind(pipeline: PipelineConfig) -> str:
    if pipeline.reranker == "none":
        return "all"
    if pipeline.filter == "none":
        return f"{pipeline.reranker}-top"
    return f"{pipeline.filter}-filtered"


def _head(example: QAExample, count: int) -> list[Passage]:
    return list(example.passages[:count])


class _Ledger:
    def __init__(self) -> None:
        self.seen: set[tuple] = set()
        self.new_spend = 0.0

    def note(self, key: tuple, cost: float, calls: int) -> tuple[float, int]:
        """Attribute `cost` to this pipeline. Count it as new spend only the first time."""
        fresh = key not in self.seen
        self.seen.add(key)
        if fresh:
            self.new_spend += cost
        return cost, calls


def project_plan(
    examples: list[QAExample],
    pipeline_names: list[str] | None = None,
    sizes: list[str] | None = None,
    cfg: dict | None = None,
) -> CostEstimate:
    cfg = cfg or block_c_config()
    matrix = build_pipelines(int(cfg["context_top_k"]["baseline"]), int(cfg["context_top_k"]["reranked"]))
    names = pipeline_names or list(CORE)
    chosen_sizes = sizes or ["small", "large"]
    output_tokens = int(cfg["max_answer_tokens"])
    ledger = _Ledger()
    rows: list[Projection] = []
    routed = False

    for size in chosen_sizes:
        generator = cfg["generators"][size]
        for name in names:
            pipeline = matrix[name]
            if pipeline.route:
                if routed:
                    continue
                routed = True
            rows.append(_project_pipeline(
                pipeline, size, generator, examples, cfg, output_tokens, ledger,
            ))

    estimate = CostEstimate(rows)
    estimate.new_spend_usd = ledger.new_spend
    return estimate


def _project_pipeline(
    pipeline: PipelineConfig,
    size: str,
    generator: str,
    examples: list[QAExample],
    cfg: dict,
    output_tokens: int,
    ledger: _Ledger,
) -> Projection:
    cost = 0.0
    calls = 0
    label = "routed" if pipeline.route else size
    for example in examples:
        stage_cost, stage_calls = _example_cost(
            pipeline, size, generator, example, cfg, output_tokens, ledger,
        )
        cost += stage_cost
        calls += stage_calls
    return Projection(pipeline.name, label, calls, cost)


def _example_cost(
    pipeline: PipelineConfig,
    size: str,
    generator: str,
    example: QAExample,
    cfg: dict,
    output_tokens: int,
    ledger: _Ledger,
) -> tuple[float, int]:
    cost = 0.0
    calls = 0
    head = _head(example, pipeline.top_k)
    if pipeline.reranker in ("jev", "llm", "open"):
        model = _decision_model(pipeline.reranker, cfg)
        tokens = sum(
            _tokens(RERANK_SPEC, {"query": example.question, "passage": {"title": p.title, "text": p.text}})
            for p in example.passages
        )
        amount = _dollars(model, tokens, DECISION_OUTPUT_TOKENS * len(example.passages), cfg)
        if cfg.get("rerank", {}).get("combine", "relevance") != "relevance":
            amount *= 2
        attributed, n_calls = ledger.note(("rerank", pipeline.reranker, example.example_id), amount, 1)
        cost += attributed
        calls += n_calls
    if pipeline.filter != "none":
        model = _decision_model(pipeline.filter, cfg)
        tokens = sum(
            _tokens(FILTER_SPEC, {"question": example.question,
                                  "passage": {"title": p.title, "text": p.text}})
            for p in head
        )
        amount = _dollars(model, tokens, DECISION_OUTPUT_TOKENS * max(1, len(head)), cfg)
        attributed, n_calls = ledger.note(("filter", pipeline.filter, example.example_id), amount, len(head))
        cost += attributed
        calls += n_calls
    if pipeline.abstain != "none":
        model = cfg["jev"]["id"] if pipeline.abstain == "jev" else cfg["decision_llm"]
        tokens = _tokens(ABSTAIN_SPEC, {"question": example.question, "context": context_payload(head)})
        amount = _dollars(model, tokens, DECISION_OUTPUT_TOKENS, cfg)
        attributed, n_calls = ledger.note(("abstain", pipeline.abstain, example.example_id), amount, 1)
        cost += attributed
        calls += n_calls
    if pipeline.route:
        tokens = _tokens(GENERATOR_TIER, {"question": example.question, "context": context_payload(head)})
        amount = _dollars(cfg["jev"]["id"], tokens, DECISION_OUTPUT_TOKENS, cfg)
        attributed, n_calls = ledger.note(("route", example.example_id), amount, 1)
        cost += attributed
        calls += n_calls

    kind = context_kind(pipeline)
    gen_passages = example.passages if kind == "all" else head
    gen_tokens = max(1, len("".join(m["content"] for m in answer_messages(example, gen_passages))) // 4)
    if pipeline.route:
        large = cfg["generators"]["large"]
        small = cfg["generators"]["small"]
        large_cost = _dollars(large, gen_tokens, output_tokens, cfg)
        small_cost = _dollars(small, gen_tokens, output_tokens, cfg)
        attributed, n_calls = ledger.note(("gen", large, kind, example.example_id), large_cost, 1)
        _, small_calls = ledger.note(("gen", small, kind, example.example_id), small_cost, 1)
        cost += attributed
        calls += n_calls + small_calls
    else:
        amount = _dollars(generator, gen_tokens, output_tokens, cfg)
        attributed, n_calls = ledger.note(("gen", generator, kind, example.example_id), amount, 1)
        cost += attributed
        calls += n_calls

    if pipeline.judge != "none":
        model = cfg["jev"]["id"] if pipeline.judge == "jev" else cfg["judge_llm"]
        claim_state = {"context": " ".join(p.text for p in head), "claim": "An example claim."}
        amount = _dollars(model, _tokens(JUDGE_SPEC, claim_state) * JUDGE_CLAIMS,
                          DECISION_OUTPUT_TOKENS * JUDGE_CLAIMS, cfg)
        attributed, n_calls = ledger.note(("judge", pipeline.judge, size, example.example_id), amount, 1)
        cost += attributed
        calls += n_calls
    return cost, calls
