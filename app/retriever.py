"""Hybrid retrieval: semantic (dense) + BM25 (sparse), fused with RRF.

Why hybrid?
-----------
* Semantic search (embeddings) captures *meaning* — good for paraphrased
  questions ("how profitable is the company?").
* BM25 keyword search captures *exact terms* — good for specific tokens
  ("R&D expenses", "Item 1A", ticker names, dollar figures).
Financial questions mix both, so combining them beats either alone.

Fusion method: Reciprocal Rank Fusion (RRF). Instead of trying to compare a
cosine similarity to a BM25 score (different scales), RRF combines *ranks*:

    score(d) = sum over result-lists L of  1 / (k + rank_L(d))

This is robust, scale-free, and is the standard production approach.
"""

from __future__ import annotations

import pickle
from dataclasses import dataclass, field
from typing import Optional

from app.config import settings
from app.chunk_embed import get_collection, tokenize


# RRF dampening constant. 60 is the value from the original RRF paper.
RRF_K = 60


@dataclass
class RetrievedChunk:
    """A single retrieved chunk with provenance and a fused score."""

    id: str
    text: str
    metadata: dict
    score: float = 0.0
    semantic_rank: Optional[int] = None
    keyword_rank: Optional[int] = None

    def citation(self) -> str:
        """Human-readable source label, e.g. 'AAPL 10-K (2023-11-03)'."""
        m = self.metadata
        return f"{m.get('ticker', '?')} {m.get('form', '?')} ({m.get('filing_date', '?')})"


# ---------------------------------------------------------------------------
# BM25 index loading (cached)
# ---------------------------------------------------------------------------
_bm25_payload: dict | None = None


def _load_bm25() -> Optional[dict]:
    """Load the pickled BM25 payload, or None if it hasn't been built yet."""
    global _bm25_payload
    if _bm25_payload is None:
        if not settings.bm25_path.exists():
            return None
        with open(settings.bm25_path, "rb") as fh:
            _bm25_payload = pickle.load(fh)
    return _bm25_payload


def reload_bm25() -> None:
    """Drop the cached BM25 payload so the next search reloads from disk."""
    global _bm25_payload
    _bm25_payload = None


# ---------------------------------------------------------------------------
# Individual retrievers
# ---------------------------------------------------------------------------
def _where_filter(ticker: Optional[str]) -> Optional[dict]:
    return {"ticker": ticker.upper()} if ticker else None


def semantic_search(query: str, k: int, ticker: Optional[str] = None) -> list[dict]:
    """Dense retrieval from ChromaDB. Returns ordered list of hit dicts."""
    collection = get_collection()
    res = collection.query(
        query_texts=[query],
        n_results=k,
        where=_where_filter(ticker),
        include=["documents", "metadatas", "distances"],
    )
    hits = []
    if res["ids"] and res["ids"][0]:
        for i, cid in enumerate(res["ids"][0]):
            hits.append(
                {
                    "id": cid,
                    "text": res["documents"][0][i],
                    "metadata": res["metadatas"][0][i],
                }
            )
    return hits


def keyword_search(query: str, k: int, ticker: Optional[str] = None) -> list[dict]:
    """Sparse BM25 retrieval over the pickled corpus."""
    payload = _load_bm25()
    if not payload:
        return []

    bm25 = payload["bm25"]
    ids = payload["ids"]
    documents = payload["documents"]
    metadatas = payload["metadatas"]

    scores = bm25.get_scores(tokenize(query))
    # Rank all docs by score, then apply optional ticker filter, then take k.
    order = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)

    hits = []
    want = ticker.upper() if ticker else None
    for idx in order:
        if want and metadatas[idx].get("ticker") != want:
            continue
        if scores[idx] <= 0:
            break
        hits.append(
            {"id": ids[idx], "text": documents[idx], "metadata": metadatas[idx]}
        )
        if len(hits) >= k:
            break
    return hits


# ---------------------------------------------------------------------------
# Hybrid fusion (RRF)
# ---------------------------------------------------------------------------
def hybrid_search(
    query: str,
    k: int | None = None,
    ticker: Optional[str] = None,
    candidate_k: int | None = None,
) -> list[RetrievedChunk]:
    """Run both retrievers and fuse their rankings with RRF.

    Args:
        query: user question.
        k: number of final results to return.
        ticker: optional company filter (e.g. "AAPL").
        candidate_k: how many candidates to pull from each retriever before
            fusion (defaults to 4*k for a good recall/precision balance).
    """
    k = k or settings.top_k
    candidate_k = candidate_k or max(k * 4, 20)

    semantic = semantic_search(query, candidate_k, ticker)
    keyword = keyword_search(query, candidate_k, ticker)

    fused: dict[str, RetrievedChunk] = {}

    def _ingest(hits: list[dict], which: str) -> None:
        for rank, hit in enumerate(hits):
            cid = hit["id"]
            chunk = fused.get(cid)
            if chunk is None:
                chunk = RetrievedChunk(
                    id=cid, text=hit["text"], metadata=hit["metadata"]
                )
                fused[cid] = chunk
            chunk.score += 1.0 / (RRF_K + rank + 1)
            if which == "semantic":
                chunk.semantic_rank = rank + 1
            else:
                chunk.keyword_rank = rank + 1

    _ingest(semantic, "semantic")
    _ingest(keyword, "keyword")

    ranked = sorted(fused.values(), key=lambda c: c.score, reverse=True)
    return ranked[:k]


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Test hybrid retrieval.")
    parser.add_argument("query", help="Question to search for.")
    parser.add_argument("--ticker", default=None, help="Filter by ticker.")
    parser.add_argument("--k", type=int, default=5)
    args = parser.parse_args()

    results = hybrid_search(args.query, k=args.k, ticker=args.ticker)
    print(f"\nTop {len(results)} chunks for: {args.query!r}\n")
    for i, r in enumerate(results, 1):
        print(f"[{i}] {r.citation()}  (rrf={r.score:.4f}, "
              f"sem={r.semantic_rank}, kw={r.keyword_rank})")
        print(f"    {r.text[:200].strip()}...\n")
