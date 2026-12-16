"""Pin one provider per model and record which request parameters it honours.

OpenRouter routes a model across providers with different quantization and parameter
support. Block B fixes one endpoint per model before any run, because sending
`temperature`, `seed` or `logprobs` with `require_parameters` makes providers that do
not support them reject the request.
"""

import json
from dataclasses import asdict, dataclass, field
from typing import Any

import httpx

from jevbench.config import CONFIGS, load_yaml
from jevbench.settings import Settings, get_settings

CAPABILITIES_PATH = CONFIGS / "model_capabilities.json"
ENDPOINTS_URL = "https://openrouter.ai/api/v1/models/{model}/endpoints"

PINNED_PARAMS = ("temperature", "seed", "logprobs", "top_logprobs", "reasoning", "structured_outputs")


@dataclass
class ModelCaps:
    model: str
    provider: str
    quantization: str | None
    price_in_per_m: float
    price_out_per_m: float
    supports: dict[str, bool] = field(default_factory=dict)
    # How to suppress a reasoning trace on variants other than V3. Empty uses the
    # runner default. "omit" sends no reasoning block. Set from `jevbench probe-call`.
    reasoning_mode: str = ""
    reasoning_note: str = ""

    def allows(self, param: str) -> bool:
        return bool(self.supports.get(param))


def load_caps() -> dict[str, ModelCaps]:
    if not CAPABILITIES_PATH.exists():
        return {}
    raw = json.loads(CAPABILITIES_PATH.read_text())
    return {model: ModelCaps(**entry) for model, entry in raw.items()}


def save_caps(caps: dict[str, ModelCaps]) -> None:
    CAPABILITIES_PATH.write_text(json.dumps(
        {model: asdict(entry) for model, entry in caps.items()}, indent=2,
    ))


def pool_models() -> list[dict[str, Any]]:
    return list(load_yaml(CONFIGS / "blockB.yaml")["models"])


def caps_for(model: str) -> ModelCaps:
    """Pinned caps, or a fallback built from blockB.yaml when probing has not run."""
    caps = load_caps()
    if model in caps:
        return caps[model]
    entry = next((item for item in pool_models() if item["id"] == model), None)
    if entry is None:
        raise KeyError(f"no capabilities for {model!r}; run `jevbench probe-models`")
    return ModelCaps(
        model=model,
        provider=entry.get("provider") or "",
        quantization=entry.get("quantization"),
        price_in_per_m=float(entry.get("price_in_per_m") or 0.0),
        price_out_per_m=float(entry.get("price_out_per_m") or 0.0),
        supports={"temperature": True, "seed": True, "logprobs": entry.get("prob_method") == "m1",
                  "top_logprobs": entry.get("prob_method") == "m1", "reasoning": False,
                  "structured_outputs": True},
    )


def select_endpoint(endpoints: list[dict[str, Any]], entry: dict[str, Any]) -> dict[str, Any]:
    """Prefer the configured provider; otherwise the cheapest one that can serve the
    model's probability method. M1 needs logprobs, everything needs structured outputs."""
    needs_logprobs = entry.get("prob_method") == "m1"
    wanted = entry.get("provider") or ""

    def usable(endpoint: dict[str, Any]) -> bool:
        supported = set(endpoint.get("supported_parameters", []))
        if "structured_outputs" not in supported:
            return False
        return not needs_logprobs or "logprobs" in supported

    candidates = [ep for ep in endpoints if usable(ep)] or list(endpoints)
    if wanted:
        named = [ep for ep in candidates if ep.get("provider_name") == wanted]
        if named:
            candidates = named
    return min(candidates, key=lambda ep: float(ep.get("pricing", {}).get("prompt", 0.0)))


def caps_from_endpoint(model: str, endpoint: dict[str, Any]) -> ModelCaps:
    supported = set(endpoint.get("supported_parameters", []))
    pricing = endpoint.get("pricing", {})
    return ModelCaps(
        model=model,
        provider=str(endpoint.get("provider_name", "")),
        quantization=endpoint.get("quantization"),
        price_in_per_m=float(pricing.get("prompt", 0.0)) * 1_000_000,
        price_out_per_m=float(pricing.get("completion", 0.0)) * 1_000_000,
        supports={param: param in supported for param in PINNED_PARAMS},
    )


def probe(settings: Settings | None = None) -> dict[str, ModelCaps]:
    """Query OpenRouter once per pool model and pin its endpoint."""
    settings = settings or get_settings()
    caps: dict[str, ModelCaps] = {}
    with httpx.Client(timeout=30.0) as client:
        for entry in pool_models():
            response = client.get(ENDPOINTS_URL.format(model=entry["id"]))
            response.raise_for_status()
            endpoints = response.json()["data"]["endpoints"]
            caps[entry["id"]] = caps_from_endpoint(entry["id"], select_endpoint(endpoints, entry))
    save_caps(caps)
    return caps
