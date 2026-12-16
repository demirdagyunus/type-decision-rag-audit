"""The outcome of one HTTP call, independent of which API served it."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class CallResult:
    ok: bool
    status: int
    body: dict[str, Any] = field(default_factory=dict)
    t_start: float = 0.0
    t_end: float = 0.0
    retries: int = 0
    error_type: str = ""
    error_message: str = ""
    cached: bool = False
    headers: dict[str, str] = field(default_factory=dict)

    @property
    def latency_ms(self) -> float:
        return (self.t_end - self.t_start) * 1000.0
