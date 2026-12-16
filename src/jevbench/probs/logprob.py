"""M1: turn token logprobs into a distribution over the allowed labels.

The first generated token is where the label is decided. Its `top_logprobs` are matched
against the labels (case-insensitive, ignoring a leading space or quote), then softmax
renormalised over the labels that appeared. Labels the model never considered stay at 0.
"""

import math
from typing import Any


def _token_text(entry: dict[str, Any]) -> str:
    token = entry.get("token", "")
    if isinstance(token, str):
        return token
    # Some providers return the raw token id alongside bytes; fall back to text fields.
    return str(entry.get("text", ""))


def _normalise(token: str) -> str:
    return token.strip().strip('"').strip("'").strip().lower()


def label_distribution(
    logprobs_content: list[dict[str, Any]] | None,
    labels: list[str],
) -> dict[str, float] | None:
    """Returns p(label) over `labels`, or None when no label token was found."""
    if not logprobs_content:
        return None

    wanted = {_normalise(label): label for label in labels}
    found: dict[str, float] = {}
    for position in logprobs_content[:4]:
        for entry in position.get("top_logprobs", []):
            key = _normalise(_token_text(entry))
            if key in wanted and wanted[key] not in found:
                found[wanted[key]] = float(entry.get("logprob", float("-inf")))
        if found:
            break

    if not found:
        return None

    capped = {label: min(logp, 0.0) for label, logp in found.items()}
    peak = max(capped.values())
    weights = {label: math.exp(logp - peak) for label, logp in capped.items()}
    total = sum(weights.values())
    return {label: (weights.get(label, 0.0) / total if total else 0.0) for label in labels}
