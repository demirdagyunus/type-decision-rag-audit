"""The P0–P9 matrix from the test plan.

P9 repeats the P5 architecture with a cheap LLM in every decision slot. That is the
control for whether a saving comes from Jev or from adding the decision stages at all.
P3o and P4o (P3-open, P4-open in the paper) repeat P3 and P4 with the open decision model
(`open_decision` in blockC.yaml, Clef-Flash) in the Jev slots, at the same top-k and threshold.
`top_k` is the number of passages the generator sees: the full pool for P0, the reranked
head for everything else.
"""

from dataclasses import dataclass
from typing import Literal

Reranker = Literal["none", "jev", "llm", "cross", "open"]
DecisionKind = Literal["none", "jev", "llm", "open"]
JudgeKind = Literal["none", "jev", "llm"]


@dataclass(frozen=True)
class PipelineConfig:
    name: str
    reranker: Reranker
    filter: DecisionKind
    abstain: DecisionKind
    route: bool
    judge: JudgeKind
    top_k: int


def build_pipelines(baseline_k: int = 10, reranked_k: int = 5) -> dict[str, PipelineConfig]:
    def pipe(
        name: str,
        reranker: Reranker,
        filter_kind: DecisionKind = "none",
        abstain: DecisionKind = "none",
        route: bool = False,
        judge: JudgeKind = "none",
    ) -> PipelineConfig:
        top_k = baseline_k if reranker == "none" else reranked_k
        return PipelineConfig(name, reranker, filter_kind, abstain, route, judge, top_k)

    return {
        "P0": pipe("P0", "none"),
        "P1": pipe("P1", "llm"),
        "P2": pipe("P2", "cross"),
        "P3": pipe("P3", "jev"),
        "P4": pipe("P4", "jev", filter_kind="jev"),
        "P5": pipe("P5", "jev", filter_kind="jev", abstain="jev"),
        "P6": pipe("P6", "jev", filter_kind="jev", abstain="jev", route=True),
        "P7": pipe("P7", "jev", filter_kind="jev", abstain="jev", judge="llm"),
        "P8": pipe("P8", "jev", filter_kind="jev", abstain="jev", judge="jev"),
        "P9": pipe("P9", "llm", filter_kind="llm", abstain="llm"),
        "P3o": pipe("P3o", "open"),
        "P4o": pipe("P4o", "open", filter_kind="open"),
    }


# The run-id and report spelling of the open-model pipelines.
DISPLAY = {"P3o": "P3-open", "P4o": "P4-open"}


PIPELINES = build_pipelines()
# The default run: the original matrix. Open-model pipelines run only when named.
CORE = [name for name in PIPELINES if name not in DISPLAY]
