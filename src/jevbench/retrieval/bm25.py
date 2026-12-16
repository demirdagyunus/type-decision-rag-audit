"""BM25 top-k retrieval with bm25s. The index is cached next to the corpus it came from."""

from pathlib import Path

import bm25s

from jevbench.data.types import Passage, Query


def build_index(passages: list[Passage], cache_dir: Path | None = None) -> bm25s.BM25:
    if cache_dir and (cache_dir / "params.index.json").exists():
        return bm25s.BM25.load(str(cache_dir), load_corpus=False)
    corpus_tokens = bm25s.tokenize([f"{p.title} {p.text}".strip() for p in passages])
    index = bm25s.BM25()
    index.index(corpus_tokens)
    if cache_dir:
        cache_dir.mkdir(parents=True, exist_ok=True)
        index.save(str(cache_dir), corpus=None)
    return index


def top_k(
    index: bm25s.BM25,
    passages: list[Passage],
    queries: list[Query],
    k: int,
) -> dict[str, list[tuple[Passage, float]]]:
    query_tokens = bm25s.tokenize([q.text for q in queries])
    results, scores = index.retrieve(query_tokens, k=k)
    out: dict[str, list[tuple[Passage, float]]] = {}
    for query, doc_indices, doc_scores in zip(queries, results, scores):
        out[query.query_id] = [
            (passages[int(doc_index)], float(score))
            for doc_index, score in zip(doc_indices, doc_scores)
            if 0 <= int(doc_index) < len(passages)
        ]
    return out
