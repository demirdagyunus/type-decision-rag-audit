"""The shared shape of every Block A role: state + a typed question + a gold label."""

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Literal

Primitive = Literal["noul", "choice", "score"]


@dataclass(frozen=True)
class QuestionSpec:
    """A versioned question definition. The same spec drives both the Jev request and the
    LLM prompt, so both sides always see the same task and the same option set."""

    name: str
    type: Primitive
    instructions: str
    criteria: dict[str, Any] | list[str]
    version: str = "v1"
    system_prompt: str = (
        "You answer a single decision question about the provided state. "
        "Respond only with the requested JSON object."
    )

    def spec_hash(self) -> str:
        payload = json.dumps(
            {"name": self.name, "type": self.type, "instructions": self.instructions,
             "criteria": self.criteria, "version": self.version},
            sort_keys=True, ensure_ascii=False,
        )
        return hashlib.sha256(payload.encode()).hexdigest()[:16]

    def jev_question(self) -> dict[str, Any]:
        question: dict[str, Any] = {"type": self.type, "instructions": self.instructions}
        if self.criteria:
            question["criteria"] = self.criteria
        return question

    @property
    def labels(self) -> list[str]:
        """Ordered label set: noul -> [false, true], choice -> option keys, score -> level index strings."""
        if self.type == "noul":
            return ["false", "true"]
        if self.type == "choice":
            assert isinstance(self.criteria, dict)
            return list(self.criteria.keys())
        return [str(i) for i in range(len(self.criteria))]

    def label_descriptions(self) -> dict[str, str]:
        if self.type == "noul":
            criteria = self.criteria if isinstance(self.criteria, dict) else {}
            return {"true": str(criteria.get("true", "yes")), "false": str(criteria.get("false", "no"))}
        if self.type == "choice":
            assert isinstance(self.criteria, dict)
            return {key: "" if value is None else str(value) for key, value in self.criteria.items()}
        return {str(i): str(level) for i, level in enumerate(self.criteria)}


@dataclass
class DecisionItem:
    example_id: str
    dataset: str
    state: Any
    gold: Any
    stratum: str = ""
    group_key: str = ""   # items sharing a group_key go in one fan-out request
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class Decision:
    """One parsed decision, plus the raw call outcome needed for the log row."""

    example_id: str
    model: str
    valid: bool
    label: str | None = None
    score: float | None = None          # probability-weighted value (score primitive, or expected label index)
    probabilities: dict[str, float] | None = None
    confidence: float | None = None
    prob_method: str = "none"
    positive_prob: float | None = None  # p(yes) for noul, p(gold-positive class) otherwise
    raw_answer: dict[str, Any] | None = None
    call: Any = None                    # clients.base.CallResult
    meta: dict[str, Any] = field(default_factory=dict)
