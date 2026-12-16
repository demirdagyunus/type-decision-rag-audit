"""Render a QuestionSpec as an LLM prompt and a strict JSON schema.

The label set is exactly the spec's criteria, so an LLM and Jev are graded on the same
decision. The schema asks for the label only; probabilities come from token logprobs
(M1) or repeated sampling (M2), never from a self-reported confidence.
"""

import json
from typing import Any

from jevbench.engine.types import QuestionSpec

STATE_CHAR_LIMIT = 60_000

# One style per family is chosen on the dev subset (plan 6.1) and then frozen.
PROMPT_STYLES: dict[str, str] = {
    "terse": (
        "You answer a single decision question about the provided state. "
        "Respond only with the requested JSON object."
    ),
    "rubric": (
        "You are grading one item against a fixed rubric. Read the state, then the "
        "label definitions, and pick the single label that fits best. Respond only "
        "with the requested JSON object."
    ),
    "expert": (
        "You are a careful information-retrieval assessor. Judge only what the state "
        "shows, ignore outside knowledge, and choose exactly one label. Respond only "
        "with the requested JSON object."
    ),
}


def _state_text(state: Any) -> str:
    if isinstance(state, str):
        text = state
    else:
        text = json.dumps(state, ensure_ascii=False, indent=2)
    if len(text) > STATE_CHAR_LIMIT:
        text = text[:STATE_CHAR_LIMIT] + "\n…[truncated]"
    return text


def _task_text(spec: QuestionSpec) -> str:
    lines = [spec.instructions, "", "Choose exactly one label:"]
    for label, description in spec.label_descriptions().items():
        lines.append(f"- {label}: {description}" if description else f"- {label}")
    return "\n".join(lines)


def messages_for(spec: QuestionSpec, state: Any, style: str | None = None) -> list[dict[str, str]]:
    system = PROMPT_STYLES[style] if style else spec.system_prompt
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": f"State:\n{_state_text(state)}\n\n{_task_text(spec)}"},
    ]


def json_schema_for(spec: QuestionSpec) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": {"label": {"type": "string", "enum": spec.labels}},
        "required": ["label"],
        "additionalProperties": False,
    }
