"""bge-reranker-v2-m3 as the task-specific reranking reference.

Scores are the raw logits; `sigmoid` maps them to a probability for the A2 threshold
baseline. Runs on MPS when available.
"""

import math

from jevbench.data.types import Passage, Query

MODEL_NAME = "BAAI/bge-reranker-v2-m3"
BATCH_SIZE = 64


def _device() -> str:
    import torch

    if torch.backends.mps.is_available():
        return "mps"
    if torch.cuda.is_available():
        return "cuda"
    return "cpu"


class CrossEncoderScorer:
    def __init__(self, model_name: str = MODEL_NAME) -> None:
        from sentence_transformers import CrossEncoder

        self.model = CrossEncoder(model_name, device=_device())

    def score(self, query: Query, passages: list[Passage]) -> list[float]:
        pairs = [(query.text, f"{p.title} {p.text}".strip()) for p in passages]
        scores = self.model.predict(pairs, batch_size=BATCH_SIZE, show_progress_bar=False)
        return [float(score) for score in scores]


def sigmoid(value: float) -> float:
    return 1.0 / (1.0 + math.exp(-value))
