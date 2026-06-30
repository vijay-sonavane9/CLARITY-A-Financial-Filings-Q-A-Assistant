# Clarity — A Financial Filings Q&A Assistant

An end-to-end, **fully open-source** Retrieval-Augmented Generation (RAG) system
that answers natural-language questions about public companies' SEC filings
(10-K / 10-Q) — with **inline citations to the source filing** so every answer
is verifiable.

Built to run at **zero cost**: a free Groq LLM, local embeddings, and a local
vector database. No OpenAI key required, anywhere — including evaluation.

```
"What are Apple's main business segments?"
  -> Apple reports across iPhone, Mac, iPad, Wearables/Home/Accessories,
     and Services [1][3].   (with clickable sources)
```

---

## ✨ Highlights

- **Hybrid retrieval** — dense semantic search (embeddings) + sparse BM25
  keyword search, fused with **Reciprocal Rank Fusion (RRF)**. Better than
  either method alone for financial questions that mix meaning and exact terms.
- **Grounded answers with citations** — the LLM answers *only* from retrieved
  context and cites each claim as `[n]`; the UI links every citation to the
  exact source excerpt and the live filing on SEC.gov.
- **Hallucination control + evaluation** — a **RAGAS** pipeline measures
  faithfulness, answer relevancy, context precision, and context recall. This
  is the difference between "a chatbot" and "an evaluated RAG system".
- **Pre-indexed + on-demand ingestion** — a curated set of popular companies is
  ready instantly; any other US-listed company is fetched from SEC EDGAR,
  indexed, and cached on first query (the latency/cost/coverage tradeoff).
- **Professional web UI** served directly by FastAPI.
- **100% free / open-source stack.**

---

## 🏗️ Architecture

```
                         ┌──────────────────────────────────────────┐
                         │                Web UI                     │
                         │     (FastAPI-served HTML/CSS/JS)           │
                         └───────────────────┬──────────────────────┘
                                             │  /api/ask, /api/ingest
                                             ▼
┌──────────────┐   ┌──────────────┐   ┌──────────────────────────────┐
│  ingest.py   │   │ chunk_embed  │   │            rag.py             │
│ SEC EDGAR    │──▶│ chunk + embed│──▶│  hybrid retrieve -> Groq LLM  │
│ fetch+parse  │   │ -> ChromaDB  │   │  -> grounded answer + cites   │
└──────────────┘   │ + BM25 index │   └──────────────┬───────────────┘
                   └──────┬───────┘                  │
                          │                          ▼
                          │                ┌──────────────────┐
                          └───────────────▶│  retriever.py    │
                                           │ semantic + BM25  │
                                           │ fused via RRF    │
                                           └──────────────────┘

                   evaluate.py ── RAGAS metrics (faithfulness, etc.)
```

### Pipeline

1. **Ingest** (`app/ingest.py`) — resolve a ticker to its SEC CIK, fetch the
   latest 10-K/10-Q via the EDGAR API, and extract clean text from the filing
   HTML. The ingestion layer is *source-agnostic*: it produces a plain `Filing`
   record, so other sources (e.g. annual-report PDFs) could be plugged in.
2. **Chunk + Embed** (`app/chunk_embed.py`) — split text into overlapping
   word-based chunks, embed each locally with `BAAI/bge-small-en-v1.5`, and
   store them (with metadata) in a persistent **ChromaDB** collection. A
   **BM25** keyword index is built over the same chunks.
3. **Retrieve** (`app/retriever.py`) — run semantic + BM25 search and fuse the
   rankings with **RRF** (scale-free, robust).
4. **Generate** (`app/rag.py`) — build a numbered context block and prompt
   **Groq** to answer strictly from it, citing sources as `[n]`.
5. **Evaluate** (`app/evaluate.py`) — score the pipeline with **RAGAS**, using
   Groq as the judge LLM and local embeddings (no OpenAI).

---

## 🧰 Tech Stack (all free / open-source)

| Layer | Choice |
|---|---|
| LLM | **Groq** free tier (`llama-3.3-70b-versatile`) |
| Embeddings | **sentence-transformers** `BAAI/bge-small-en-v1.5` (local) |
| Vector DB | **ChromaDB** (local, persistent) |
| Keyword search | **rank-bm25** |
| Data source | **SEC EDGAR** API |
| Backend | **FastAPI** + Uvicorn |
| Frontend | Vanilla HTML/CSS/JS (no build step) |
| Evaluation | **RAGAS** (wired to Groq + local embeddings) |

---

## 🚀 Setup

### 1. Prerequisites
- Python 3.10+
- A free Groq API key — get one at <https://console.groq.com> → API Keys

### 2. Install
```bash
# (recommended) create a virtual environment
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure
Open `.env` and fill in the two values:
```env
GROQ_API_KEY=your_free_groq_key
SEC_USER_AGENT=Your Name your-email@example.com
```
> SEC EDGAR requires a descriptive `User-Agent`. No signup — just your name and
> email. The first run also downloads the embedding model (~130 MB) once.

### 4. Build the initial corpus
```bash
# fetch the curated companies' latest 10-Ks from SEC EDGAR
python -m app.ingest --all

# chunk, embed into ChromaDB, and build the BM25 index
python -m app.chunk_embed
```

### 5. Run
```bash
uvicorn app.main:app --reload
# or:  python -m app.main
```
Open <http://127.0.0.1:8000> 🎉

---

## 💬 Usage

**Web UI** — pick a company (or "All"), type a question, get a cited answer.
Type any other ticker in the sidebar to index it on demand.

**Command line:**
```bash
# Ingest a single company on demand
python -m app.ingest NFLX --form 10-K
python -m app.chunk_embed

# Test retrieval only
python -m app.retriever "research and development expenses" --ticker AAPL

# Ask end-to-end
python -m app.rag "What are the key risk factors?" --ticker TSLA
```

**API** (see interactive docs at `/docs`):
| Method | Route | Body |
|---|---|---|
| GET | `/api/health` | — |
| GET | `/api/companies` | — |
| GET | `/api/stats` | — |
| POST | `/api/ingest` | `{"ticker": "NVDA", "form": "10-K"}` |
| POST | `/api/ask` | `{"question": "...", "ticker": "AAPL"}` |

---

## 📊 Evaluation (the part that impresses)

```bash
python -m app.evaluate
```
Runs the RAG pipeline over a sample question set and reports RAGAS metrics:

| Metric | What it measures |
|---|---|
| **faithfulness** | Is the answer grounded in retrieved context? (anti-hallucination) |
| **answer_relevancy** | Does the answer address the question? |
| **context_precision** | Are retrieved chunks relevant (signal vs noise)? |
| **context_recall** | Did retrieval surface the needed info? |

Results print to the console and are saved to `data/eval_results.json`. Provide
your own set with `--dataset my_eval.json` (a JSON list of
`{question, ticker, reference}`).

> Tip: edit `SAMPLE_EVAL_SET` in `app/evaluate.py` with questions whose
> reference answers you've verified against your indexed filings — that gives
> the most meaningful scores to put on your resume.

---

## 📁 Project structure
```
.
├── app/
│   ├── config.py        # settings + curated company list
│   ├── ingest.py        # SEC EDGAR fetch + parse
│   ├── chunk_embed.py   # chunking, embeddings -> ChromaDB, BM25 index
│   ├── retriever.py     # hybrid semantic + BM25 search (RRF)
│   ├── rag.py           # retrieval + Groq generation with citations
│   ├── evaluate.py      # RAGAS evaluation pipeline
│   └── main.py          # FastAPI app + routes
├── frontend/            # professional web UI (HTML/CSS/JS)
├── data/                # filings + Chroma store + BM25 (gitignored)
├── requirements.txt
└── .env                 # your keys (gitignored)
```

---

## 🎯 Resume talking points

- Built an **end-to-end RAG system** over SEC filings with **source-grounded
  citations**, using **hybrid retrieval (semantic + BM25 fused with RRF)**.
- Implemented a **RAGAS evaluation pipeline** (faithfulness, answer relevancy,
  context precision/recall) to quantify answer quality and reduce hallucination.
- Designed a **pre-indexed + on-demand ingestion** strategy, balancing latency,
  cost, and coverage.
- Shipped a **FastAPI** backend and a **professional web UI**, fully on an
  **open-source, zero-cost stack** (Groq + local embeddings + ChromaDB).

---

## ⚠️ Notes & limitations

- **Not financial advice.** Answers are generated from filings for information
  only.
- **No authentication.** This app is built to run locally for a single user. Do
  not expose it to the public internet without adding auth, rate limiting, and
  hardened input validation.
- Filing HTML parsing extracts text well but does not yet fully reconstruct
  complex financial tables — a natural next improvement.
- US-listed companies only (SEC EDGAR). The ingestion layer is designed to be
  extended to other sources.

## 📄 License
MIT — free to use, learn from, and build on.
