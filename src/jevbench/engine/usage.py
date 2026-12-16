"""Read token usage and cost out of an API response body."""

from typing import Any

from jevbench.clients.base import CallResult


def usage_of(result: CallResult) -> tuple[int, int, float]:
    usage: dict[str, Any] = result.body.get("usage") or {}
    return (
        int(usage.get("input_tokens") or usage.get("prompt_tokens") or 0),
        int(usage.get("output_tokens") or usage.get("completion_tokens") or 0),
        float(usage.get("cost") or 0.0),
    )


def provider_of(result: CallResult) -> str:
    provider = result.body.get("provider")
    if isinstance(provider, str):
        return provider
    # OpenRouter chat responses report the provider per generation.
    choices = result.body.get("choices") or []
    if choices:
        return str(choices[0].get("provider", ""))
    return ""


def model_returned(result: CallResult, requested: str) -> str:
    return str(result.body.get("model") or requested)
