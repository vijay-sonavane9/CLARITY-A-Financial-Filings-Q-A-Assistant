"""RAG core: retrieve context, then generate a grounded answer with Groq.

Responsibilities
----------------
* Build a numbered context block from retrieved chunks.
* Prompt the Groq LLM to answer ONLY from that context and cite sources as
  [1], [2], ... (grounding => fewer hallucinations).
* Return the answer together with structured source metadata so the UI can
  show exactly where each fact came from.
* Optionally trigger on-demand ingestion when a user asks about a company that
  is not yet indexed (the "advanced" coverage feature).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from groq import Groq

from app.config import settings
from app.retriever import hybrid_search, RetrievedChunk


SYSTEM_PROMPT = (
    "You are Clarity, a precise financial-filings analyst. You answer questions "
    "strictly using the provided excerpts from SEC filings (10-K / 10-Q).\n\n"
    "Rules:\n"
    "1. Use ONLY the information in the numbered context. Do not use outside "
    "knowledge or make up figures.\n"
    "2. Cite every claim with the bracketed source number(s) it came from, e.g. "
    "'R&D expense was $29.9B [2].'\n"
    "3. If the context does not contain the answer, say so plainly: 'The "
    "provided filings do not contain this information.' Do not guess.\n"
    "4. Be concise and factual. Prefer exact numbers, dates, and terms from the "
    "filings. Use a short markdown list when reporting multiple figures."
)


@dataclass
class Source:
    """A citation source returned to the caller/UI."""

    n: int
    citation: str
    ticker: str
    form: str
    filing_date: str
    source_url: str
    excerpt: str


@dataclass
class RAGResponse:
    """The full result of a RAG query."""

    answer: str
    sources: list[Source] = field(default_factory=list)
    used_on_demand_ingestion: bool = False
    model: str = ""

    def to_dict(self) -> dict:
        return {
            "answer": self.answer,
            "sources": [s.__dict__ for s in self.sources],
            "used_on_demand_ingestion": self.used_on_demand_ingestion,
            "model": self.model,
        }


_groq_client: Groq | None = None


def get_groq_client() -> Groq:
    """Return a cached Groq client (validates the API key first)."""
    global _groq_client
    if _groq_client is None:
        settings.require_groq()
        _groq_client = Groq(api_key=settings.groq_api_key)
    return _groq_client


def _build_context(chunks: list[RetrievedChunk]) -> str:
    """Render retrieved chunks into a numbered context block for the prompt."""
    blocks = []
    for i, c in enumerate(chunks, 1):
        blocks.append(f"[{i}] Source: {c.citation()}\n{c.text}")
    return "\n\n---\n\n".join(blocks)


def _ensure_indexed(ticker: str) -> bool:
    """On-demand ingestion: if a ticker isn't indexed yet, fetch + index it.

    Returns True if ingestion actually happened. This implements the
    coverage/latency tradeoff: popular companies are pre-indexed for instant
    answers; anything else is fetched once, then cached for future queries.
    """
    from app.chunk_embed import get_collection, index_filing, build_bm25_index
    from app.retriever import reload_bm25
    from app.ingest import ingest_company

    collection = get_collection()
    existing = collection.get(where={"ticker": ticker.upper()}, limit=1)
    if existing["ids"]:
        return False  # already indexed

    filing = ingest_company(ticker, form="10-K")
    index_filing(filing)
    build_bm25_index()
    reload_bm25()
    return True


def answer_question(
    question: str,
    ticker: Optional[str] = None,
    k: int | None = None,
    allow_on_demand: bool = True,
    temperature: float = 0.1,
) -> RAGResponse:
    """Answer a question via hybrid retrieval + Groq generation.

    Args:
        question: the user's question.
        ticker: optional company filter; also enables on-demand ingestion.
        k: number of context chunks to retrieve.
        allow_on_demand: if True and a ticker is given but not indexed, fetch it.
        temperature: low by default for factual, deterministic answers.
    """
    k = k or settings.top_k
    used_on_demand = False

    # On-demand coverage: ingest an unknown company the first time it's asked.
    if ticker and allow_on_demand:
        try:
            used_on_demand = _ensure_indexed(ticker)
        except Exception as exc:
            return RAGResponse(
                answer=(
                    f"I couldn't retrieve filings for '{ticker.upper()}'. "
                    f"Please check the ticker symbol. (Details: {exc})"
                ),
                model=settings.groq_model,
            )

    chunks = hybrid_search(question, k=k, ticker=ticker)

    if not chunks:
        return RAGResponse(
            answer=(
                "No indexed filings matched your question. Try ingesting a "
                "company first, or rephrase your question."
            ),
            used_on_demand_ingestion=used_on_demand,
            model=settings.groq_model,
        )

    context = _build_context(chunks)
    user_prompt = (
        f"Context excerpts from SEC filings:\n\n{context}\n\n"
        f"Question: {question}\n\n"
        "Answer using only the context above, citing sources as [n]."
    )

    client = get_groq_client()
    completion = client.chat.completions.create(
        model=settings.groq_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
        max_tokens=1024,
    )
    answer = completion.choices[0].message.content.strip()

    sources = [
        Source(
            n=i,
            citation=c.citation(),
            ticker=c.metadata.get("ticker", ""),
            form=c.metadata.get("form", ""),
            filing_date=c.metadata.get("filing_date", ""),
            source_url=c.metadata.get("source_url", ""),
            excerpt=c.text[:300].strip(),
        )
        for i, c in enumerate(chunks, 1)
    ]

    return RAGResponse(
        answer=answer,
        sources=sources,
        used_on_demand_ingestion=used_on_demand,
        model=settings.groq_model,
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Ask Clarity a question.")
    parser.add_argument("question", help="Your question.")
    parser.add_argument("--ticker", default=None, help="Company ticker filter.")
    parser.add_argument("--k", type=int, default=None)
    args = parser.parse_args()

    resp = answer_question(args.question, ticker=args.ticker, k=args.k)
    print("\n=== ANSWER ===\n")
    print(resp.answer)
    print("\n=== SOURCES ===")
    for s in resp.sources:
        print(f"[{s.n}] {s.citation}  {s.source_url}")
    if resp.used_on_demand_ingestion:
        print("\n(Note: company was ingested on demand for this query.)")
