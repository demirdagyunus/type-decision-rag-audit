"""Per-query cost arithmetic for Block C.

Headline cost uses the usage dollars logged on each call. Sensitivity analysis
replaces the Jev portion with input tokens times the list price times a multiplier,
and adds a human-handoff scenario on top. Retrieval is a flat per-query figure
because every pipeline pays the same first-stage search.
"""


def component_cost(
    retrieval: float,
    decision: float,
    generation: float,
    verify: float,
    handoff: bool,
    human: float,
) -> float:
    """C_total = retrieval + decision + generation + verification + P(handoff) * human.

    `generation` and `verify` are already zero when that stage did not run, so the
    probability of generating is folded into the caller.
    """
    return retrieval + decision + generation + verify + (human if handoff else 0.0)


def compute_usd(compute_ms: float, usd_per_hour: float) -> float:
    """Local hardware time priced at an hourly rate, assuming the machine is fully used."""
    return compute_ms / 3_600_000 * usd_per_hour


def jev_listed(input_tokens: int, price_per_m: float, multiplier: float) -> float:
    return input_tokens / 1_000_000 * price_per_m * multiplier


def reprice_jev(
    api_cost: float,
    jev_usage: float,
    jev_input_tokens: int,
    price_per_m: float,
    multiplier: float,
) -> float:
    """Swap the logged Jev usage cost for input tokens at the list price."""
    return api_cost - jev_usage + jev_listed(jev_input_tokens, price_per_m, multiplier)


def pipeline_total(
    api_cost: float,
    queries: int,
    retrieval_each: float,
    handoffs: int,
    human: float,
    jev_usage: float,
    jev_input_tokens: int,
    price_per_m: float,
    multiplier: float = 1.0,
    list_price: bool = False,
) -> float:
    """Headline totals keep the logged usage cost. Sensitivity passes `list_price`."""
    api = (
        reprice_jev(api_cost, jev_usage, jev_input_tokens, price_per_m, multiplier)
        if list_price else api_cost
    )
    return api + queries * retrieval_each + handoffs * human
