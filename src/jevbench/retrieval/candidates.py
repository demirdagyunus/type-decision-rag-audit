"""Build and cache the candidate pools for reranking.

Each pool is one parquet file per dataset and retriever: one row per (query, candidate)
pair with the first-stage score and the graded relevance, so the rerankers never need to
touch the corpus again.
"""

from pathlib import Path

import pandas as pd

from jevbench.data.beir import load_corpus, load_qrels, load_queries
from jevbench.data.types import Query, RetrievalExample
from jevbench.retrieval import bm25, dense
from jevbench.settings import Settings, get_settings

RETRIEVERS = ("bm25", "dense")


def candidates_path(dataset: str, retriever: str, settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    return settings.data_dir / "candidates" / dataset / f"{retriever}.parquet"


def build_candidates(dataset: str, retriever: str, k: int = 50, settings: Settings | None = None) -> Path:
    settings = settings or get_settings()
    path = candidates_path(dataset, retriever, settings)
    if path.exists():
        return path

    corpus = load_corpus(dataset)
    passages = list(corpus.values())
    queries = load_queries(dataset)
    qrels = load_qrels(dataset)
    queries = [q for q in queries if q.query_id in qrels]

    cache = settings.cache_dir / "retrieval" / dataset
    if retriever == "bm25":
        index = bm25.build_index(passages, cache / "bm25")
        hits = bm25.top_k(index, passages, queries, k)
    elif retriever == "dense":
        embeddings = dense.corpus_embeddings(passages, cache / "dense.npy")
        hits = dense.top_k(passages, embeddings, queries, k)
    else:
        raise ValueError(f"unknown retriever {retriever!r}")

    rows = []
    for query in queries:
        for rank, (passage, score) in enumerate(hits.get(query.query_id, []), start=1):
            rows.append({
                "query_id": query.query_id,
                "query": query.text,
                "stratum": query.stratum,
                "doc_id": passage.doc_id,
                "title": passage.title,
                "text": passage.text,
                "first_stage_score": score,
                "first_stage_rank": rank,
                "relevance": qrels.get(query.query_id, {}).get(passage.doc_id, 0),
            })
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_parquet(path)
    return path


def load_candidates(dataset: str, retriever: str, query_ids: set[str] | None = None,
                    settings: Settings | None = None) -> list[RetrievalExample]:
    path = candidates_path(dataset, retriever, settings)
    frame = pd.read_parquet(path)
    if query_ids is not None:
        frame = frame[frame["query_id"].isin(query_ids)]

    examples = []
    for query_id, group in frame.groupby("query_id", sort=False):
        group = group.sort_values("first_stage_rank")
        head = group.iloc[0]
        from jevbench.data.types import Passage

        examples.append(
            RetrievalExample(
                query=Query(query_id=str(query_id), text=head["query"], stratum=head["stratum"]),
                candidates=[
                    Passage(doc_id=row.doc_id, text=row.text, title=row.title)
                    for row in group.itertuples()
                ],
                qrels={row.doc_id: int(row.relevance) for row in group.itertuples() if row.relevance > 0},
                dataset=dataset,
                meta={"retriever": retriever},
            )
        )
    return examples
