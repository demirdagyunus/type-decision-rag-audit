"""Projection for the robustness calls. Replay, taxonomy and the threshold sweep read old logs."""

from jevbench.engine.budget import block_e_config
from jevbench.roles.blockE.robustness import CONDITIONS


def project_block_e(context_tokens: list[int], cfg: dict | None = None) -> float:
    cfg = cfg or block_e_config()
    price = float(cfg["jev"]["price_in_per_m"]) / 1_000_000
    # Permutation is two choice calls; the other conditions are one call each.
    calls_per_item = len(CONDITIONS) + 1
    long_tokens = int(cfg["long_tokens"])
    tokens = 0
    for size in context_tokens:
        tokens += size * (calls_per_item - 1) + size + long_tokens
    return tokens * price * 1.2
