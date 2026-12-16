"""One JSONL row per API call, following section 12 of the test plan.

Every analysis must be reproducible from these rows alone, so the row carries the
decision, the full probability distribution, the request parameters, token usage and
both client-side and server-side timing.
"""

from typing import Any, Literal

from pydantic import BaseModel, Field

ProbMethod = Literal["jev", "m1", "m2", "m3", "argmax_only", "local", "none"]


class CallLog(BaseModel):
    run_id: str
    test_block: str = "A"
    role: str
    variant: str = "V1"
    example_id: str
    dataset: str
    stratum: str = ""

    model_requested: str
    model_returned: str = ""
    provider_served: str = ""
    request_params: dict[str, Any] = Field(default_factory=dict)
    prompt_hash: str = ""
    question_spec_hash: str = ""

    decision: Any = None
    probabilities: dict[str, float] | None = None
    prob_method: ProbMethod = "none"
    valid_output: bool = False

    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0

    t_start: float = 0.0
    t_end: float = 0.0
    latency_ms: float = 0.0
    server_latency_ms: float | None = None

    http_status: int = 0
    error_type: str = ""
    error_message: str = ""
    retries: int = 0

    gold_label: Any = None
    warmup: bool = False
    cached: bool = False

    # Role-specific context needed to rebuild metrics, e.g. query_id and rank for A1.
    meta: dict[str, Any] = Field(default_factory=dict)
