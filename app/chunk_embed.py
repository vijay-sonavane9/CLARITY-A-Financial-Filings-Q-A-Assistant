"""Chunking, embedding, and indexing.

Pipeline:
1. Split a filing's text into overlapping, word-based chunks.
2. Embed each chunk locally with a sentence-transformers model (free, offline).
3. Store chunks + embeddings + metadata in a persistent ChromaDB collection.
4. (Re)build a BM25 keyword index over the same chunks for hybrid retrieval.

The local embedding model (BAAI/bge-small-en-v1.5) is downloaded once from
HuggingFace and then runs entirely on-device — no API, no cost.
"""

from __future__ import annotations

import json
import pickle
import re
from pathlib import Path
from typing import Iterable

import chromadb
from chromadb.utils import embedding_functions

from app.config import settings
from app.ingest import Filing


COLLECTION_NAME = "filings"

# Lazy singletons (loading the embedding model is expensive).
_client: chromadb.ClientAPI | None = None
_embed_fn = None


def get_embedding_function():
    """Return a cached sentence-transformers embedding function for Chroma."""
    global _embed_fn
    if _embed_fn is None:
        _embed_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=settings.embedding_model
        )
    return _embed_fn


def get_client() -> chromadb.ClientAPI:
    """Return a cached persistent ChromaDB client."""
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=str(settings.chroma_path))
    return _client


def get_collection():
    """Get or create the filings collection with our embedding function."""
    return get_client().get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=get_embedding_function(),
        metadata={"hnsw:space": "cosine"},
    )


# ---------------------------------------------------------------------------
# Chunking
# ---------------------------------------------------------------------------
def chunk_text(
    text: str,
    chunk_size: int | None = None,
    overlap: int | None = None,
) -> list[str]:
    """Split text into overlapping word-based chunks.

    Word-based chunking keeps chunks of a predictable size while avoiding
    cutting in the middle of a word. Overlap preserves context across chunk
    boundaries so answers near a boundary are not lost.
    """
    chunk_size = chunk_size or settings.chunk_size
    overlap = overlap or settings.chunk_overlap

    words = text.split()
    if not words:
        return []

    step = max(1, chunk_size - overlap)
    chunks: list[str] = []
    for start in range(0, len(words), step):
        window = words[start : start + chunk_size]
        if not window:
            break
        chunk = " ".join(window).strip()
        if len(chunk) > 50:  # skip trivially small tail chunks
            chunks.append(chunk)
        if start + chunk_size >= len(words):
            break
    return chunks


# ---------------------------------------------------------------------------
# Indexing into ChromaDB
# ---------------------------------------------------------------------------
def _chunk_id(filing: Filing, idx: int) -> str:
    return f"{filing.ticker}_{filing.form}_{filing.filing_date}_{idx}"


def index_filing(filing: Filing) -> int:
    """Chunk, embed, and upsert a single filing into ChromaDB.

    Returns the number of chunks indexed. Safe to call repeatedly: existing
    chunk IDs are upserted (no duplicates).
    """
    collection = get_collection()
    chunks = chunk_text(filing.text)
    if not chunks:
        return 0

    ids = [_chunk_id(filing, i) for i in range(len(chunks))]
    base_meta = filing.metadata()
    metadatas = [
        {**base_meta, "chunk_index": i} for i in range(len(chunks))
    ]

    # Upsert in batches to keep memory bounded.
    batch = 128
    for s in range(0, len(chunks), batch):
        collection.upsert(
            ids=ids[s : s + batch],
            documents=chunks[s : s + batch],
            metadatas=metadatas[s : s + batch],
        )
    return len(chunks)


def _load_saved_filings() -> Iterable[Filing]:
    """Reconstruct Filing objects from files saved by ingest.save_filing."""
    for json_path in sorted(settings.filings_path.glob("*.json")):
        txt_path = json_path.with_suffix(".txt")
        if not txt_path.exists():
            continue
        meta = json.loads(json_path.read_text(encoding="utf-8"))
        text = txt_path.read_text(encoding="utf-8")
        yield Filing(text=text, **meta)


def index_all_saved_filings() -> dict:
    """Index every filing previously saved to disk. Rebuilds BM25 afterwards."""
    summary = {"filings": 0, "chunks": 0}
    for filing in _load_saved_filings():
        n = index_filing(filing)
        summary["filings"] += 1
        summary["chunks"] += n
        print(f"[index] {filing.ticker} {filing.form}: {n} chunks")
    build_bm25_index()
    return summary


# ---------------------------------------------------------------------------
# BM25 keyword index (for hybrid retrieval)
# ---------------------------------------------------------------------------
_TOKEN_RE = re.compile(r"[A-Za-z0-9]+")


def tokenize(text: str) -> list[str]:
    """Simple lowercase alphanumeric tokenizer used by the BM25 index."""
    return _TOKEN_RE.findall(text.lower())


def build_bm25_index() -> int:
    """Build a BM25 index over ALL chunks currently in ChromaDB.

    Persists the tokenized corpus + aligned ids/documents/metadatas so the
    retriever can load it without recomputing. Returns the chunk count.
    """
    from rank_bm25 import BM25Okapi

    collection = get_collection()
    data = collection.get(include=["documents", "metadatas"])
    ids = data["ids"]
    documents = data["documents"]
    metadatas = data["metadatas"]

    if not documents:
        return 0

    tokenized = [tokenize(doc) for doc in documents]
    bm25 = BM25Okapi(tokenized)

    payload = {
        "bm25": bm25,
        "ids": ids,
        "documents": documents,
        "metadatas": metadatas,
    }
    with open(settings.bm25_path, "wb") as fh:
        pickle.dump(payload, fh)
    print(f"[bm25] indexed {len(documents)} chunks -> {settings.bm25_path.name}")
    return len(documents)


def reset_index() -> None:
    """Delete the Chroma collection and BM25 index (fresh start)."""
    try:
        get_client().delete_collection(COLLECTION_NAME)
    except Exception:
        pass
    Path(settings.bm25_path).unlink(missing_ok=True)
    print("[reset] cleared Chroma collection and BM25 index.")


def collection_stats() -> dict:
    """Return basic stats about the current index."""
    collection = get_collection()
    return {"chunks": collection.count()}


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Chunk + embed + index filings.")
    parser.add_argument("--reset", action="store_true", help="Clear the index first.")
    parser.add_argument(
        "--bm25-only", action="store_true", help="Only (re)build the BM25 index."
    )
    args = parser.parse_args()

    if args.reset:
        reset_index()
    if args.bm25_only:
        build_bm25_index()
    else:
        result = index_all_saved_filings()
        print(f"\nIndexed {result['filings']} filings, {result['chunks']} chunks.")
        print(f"Total chunks in collection: {collection_stats()['chunks']}")
