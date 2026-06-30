"""FastAPI application for Clarity.

Exposes the RAG system over a small JSON API and serves the web UI.

Routes
------
GET  /                 -> the web UI (frontend/index.html)
GET  /api/health       -> service + config status
GET  /api/companies    -> curated + currently-indexed companies
GET  /api/stats        -> index statistics
POST /api/ingest       -> fetch + index a company on demand
POST /api/ask          -> ask a question (hybrid retrieval + Groq answer)

Note on security: this app ships WITHOUT authentication because it is intended
to run locally for a single user / demo. Do NOT expose it directly to the
public internet without adding auth, rate limiting, and input validation.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.config import settings, DEFAULT_COMPANIES
from app.rag import answer_question

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = FastAPI(
    title="Clarity — Financial Filings Q&A",
    description="An open-source RAG system for SEC filings, powered by Groq.",
    version="1.0.0",
)

# Permissive CORS for local development / demo convenience.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ----- Request / response models -----
class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, description="The user's question.")
    ticker: Optional[str] = Field(None, description="Optional company filter, e.g. AAPL.")
    k: Optional[int] = Field(None, ge=1, le=20, description="Chunks to retrieve.")


class IngestRequest(BaseModel):
    ticker: str = Field(..., min_length=1, description="Company ticker to ingest.")
    form: str = Field("10-K", description="Filing form, e.g. 10-K or 10-Q.")


# ----- Routes -----
@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "groq_key_set": bool(settings.groq_api_key),
        "sec_user_agent_set": bool(settings.sec_user_agent),
        "model": settings.groq_model,
        "embedding_model": settings.embedding_model,
    }


@app.get("/api/stats")
def stats() -> dict:
    from app.chunk_embed import collection_stats

    collection_stats_data = collection_stats()
    return {"indexed_chunks": collection_stats_data["chunks"]}


@app.get("/api/companies")
def companies() -> dict:
    """Return curated companies and which tickers are currently indexed."""
    from app.chunk_embed import get_collection

    indexed: set[str] = set()
    try:
        data = get_collection().get(include=["metadatas"])
        for m in data["metadatas"] or []:
            t = m.get("ticker")
            if t:
                indexed.add(t)
    except Exception:
        pass

    curated = [
        {"ticker": t, "name": info["name"], "indexed": t in indexed}
        for t, info in DEFAULT_COMPANIES.items()
    ]
    return {"curated": curated, "indexed": sorted(indexed)}


@app.post("/api/ingest")
def ingest(req: IngestRequest) -> dict:
    """Fetch + index a company's latest filing on demand."""
    from app.ingest import ingest_company
    from app.chunk_embed import index_filing, build_bm25_index
    from app.retriever import reload_bm25

    try:
        filing = ingest_company(req.ticker, form=req.form)
        n_chunks = index_filing(filing)
        build_bm25_index()
        reload_bm25()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return {
        "ticker": filing.ticker,
        "company": filing.company,
        "form": filing.form,
        "filing_date": filing.filing_date,
        "chunks_indexed": n_chunks,
        "source_url": filing.source_url,
    }


@app.post("/api/ask")
def ask(req: AskRequest) -> dict:
    """Answer a question using hybrid retrieval + Groq generation."""
    try:
        resp = answer_question(req.question, ticker=req.ticker, k=req.k)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    return resp.to_dict()


# ----- Frontend (mounted last so /api/* takes precedence) -----
@app.get("/")
def index() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="static")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
