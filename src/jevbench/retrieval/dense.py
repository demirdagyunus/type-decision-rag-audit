"""Dense top-k retrieval with bge-base-en-v1.5.

Embeddings are cached as a numpy array so the corpus is encoded once. Runs on Apple
Silicon's MPS backend when available, otherwise CPU.
"""

from pathlib import Path

import numpy as np

from jevbench.data.types import Passage, Query

MODEL_NAME = "BAAI/bge-base-en-v1.5"
BATCH_SIZE = 128


def _device() -> str:
    import torch

    if torch.backends.mps.is_available():
        return "mps"
    if torch.cuda.is_available():
        return "cuda"
    return "cpu"


def _encode(model, texts: list[str]) -> np.ndarray:
    embeddings = model.encode(
        texts, batch_size=BATCH_SIZE, normalize_embeddings=True,
        show_progress_bar=True, convert_to_numpy=True,
    )
    return np.asarray(embeddings, dtype=np.float32)


def corpus_embeddings(passages: list[Passage], cache_path: Path) -> np.ndarray:
    if cache_path.exists():
        return np.load(cache_path)
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(MODEL_NAME, device=_device())
    texts = [f"{p.title} {p.text}".strip() for p in passages]
    embeddings = _encode(model, texts)
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    np.save(cache_path, embeddings)
    return embeddings


def top_k(
    passages: list[Passage],
    embeddings: np.ndarray,
    queries: list[Query],
    k: int,
) -> dict[str, list[tuple[Passage, float]]]:
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(MODEL_NAME, device=_device())
    query_embeddings = _encode(model, [q.text for q in queries])
    scores = query_embeddings @ embeddings.T

    out: dict[str, list[tuple[Passage, float]]] = {}
    for query, row in zip(queries, scores):
        if k < len(row):
            chosen = np.argpartition(row, -k)[-k:]
            chosen = chosen[np.argsort(row[chosen])[::-1]]
        else:
            chosen = np.argsort(row)[::-1]
        out[query.query_id] = [(passages[int(i)], float(row[int(i)])) for i in chosen]
    return out
