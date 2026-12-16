"""Project the cost of a Block B run before any call is made.

Input tokens are estimated as characters / 4 of the rendered prompt, output tokens as a
flat allowance per decision (larger for V3, which writes a rationale). V4 multiplies by
the self-consistency sample count. The numbers are deliberately rough: the budget guard
compares them against the real spend and stops a run that overshoots.
"""

from dataclasses import dataclass

from jevbench.clients.capabilities import caps_for
from jevbench.engine.budget import block_b_config
from jevbench.engine.prompts import messages_for
from jevbench.engine.types import DecisionItem, QuestionSpec
from jevbench.roles.blockB.specs import spec_for
from jevbench.roles.blockB.subset import decision_entries, fraction_for, is_decision_model, model_entry

OUTPUT_TOKENS = {"V1": 8, "V2": 8, "V3": 120, "V4": 8}


@dataclass
class Projection:
    role: str
    model: str
    variant: str
    decisions: int
    calls: int
    input_tokens: int
    output_tokens: int
    cost_usd: float


def _tokens(text: str) -> int:
    return len(text) // 4


def project(role: str, model: str, variant: str, items: list[DecisionItem],
            spec: QuestionSpec | None = None) -> Projection:
    cfg = block_b_config()
    spec = spec or spec_for(role)
    price_in, price_out = _prices(model, cfg)

    prompt_tokens = [_tokens("".join(m["content"] for m in messages_for(spec, item.state))) for item in items]
    calls = len(items)
    samples = cfg["m2_samples"] if variant == "V4" else 1
    input_tokens = sum(prompt_tokens) * samples
    output_tokens = len(items) * OUTPUT_TOKENS[variant] * samples

    if variant == "V2":
        # One call per query/answer group; the prompt is shared, so count it once per group.
        groups = {item.meta.get("query_id") or item.group_key or item.example_id for item in items}
        calls = len(groups)
        input_tokens = int(sum(prompt_tokens) * 0.6)

    cost = input_tokens / 1_000_000 * price_in + output_tokens / 1_000_000 * price_out
    if is_decision_model(model, cfg):
        cost = input_tokens / 1_000_000 * price_in
    return Projection(role, model, variant, len(items), calls, input_tokens, output_tokens, cost)


def _prices(model: str, cfg: dict) -> tuple[float, float]:
    if is_decision_model(model, cfg):
        return float(model_entry(model)["price_in_per_m"]), 0.0
    try:
        caps = caps_for(model)
        return caps.price_in_per_m, caps.price_out_per_m
    except KeyError:
        entry = next(item for item in cfg["models"] if item["id"] == model)
        return float(entry["price_in_per_m"]), float(entry["price_out_per_m"])


def project_plan(items_of: dict[str, list[DecisionItem]]) -> list[Projection]:
    """One projection per (role, model, variant) the plan intends to run."""
    cfg = block_b_config()
    projections = []
    for role, items in items_of.items():
        for entry in [*cfg["models"], *decision_entries(cfg), cfg["jev"]]:
            model = entry["id"]
            for variant, fraction in entry.get("variants", {}).items():
                count = max(1, round(len(items) * float(fraction)))
                projections.append(project(role, model, variant, items[:count]))
    return projections


def planned_variants(model: str) -> dict[str, float]:
    return {variant: fraction_for(model, variant) for variant in model_entry_variants(model)}


def model_entry_variants(model: str) -> dict[str, float]:
    entry = model_entry(model)
    return dict(entry.get("variants", {}))
