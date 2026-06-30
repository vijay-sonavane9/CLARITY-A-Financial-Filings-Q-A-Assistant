"""Generate a CODE-focused technical PDF for the Clarity RAG project.

Covers backend, frontend, vector DB, FastAPI, retrieval, generation, and
evaluation — with real code samples (curated from the actual source files)
and beginner-friendly explanations.

Run:  python build_code_guide_pdf.py
Output: Clarity_Code_Guide.pdf
"""

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle,
    PageBreak, ListFlowable, ListItem, HRFlowable, Preformatted, NextPageTemplate,
)

# --- palette ---
NAVY = colors.HexColor("#0f2540")
BLUE = colors.HexColor("#1d6fb8")
ACCENT = colors.HexColor("#2aa775")
LIGHT = colors.HexColor("#eef3f8")
LIGHTER = colors.HexColor("#f6f9fc")
GREY = colors.HexColor("#5b6b7b")
CODEBG = colors.HexColor("#0d1b2a")
CODEFG = colors.HexColor("#dbe7f3")
BORDER = colors.HexColor("#cdd9e5")

OUTPUT = "Clarity_Code_Guide.pdf"
ss = getSampleStyleSheet()

S = {
    "Title": ParagraphStyle("t", parent=ss["Title"], fontName="Helvetica-Bold",
                            fontSize=28, textColor=NAVY, leading=32, alignment=TA_CENTER),
    "Sub": ParagraphStyle("s", parent=ss["Normal"], fontName="Helvetica", fontSize=12.5,
                          textColor=BLUE, leading=17, alignment=TA_CENTER),
    "Note": ParagraphStyle("n", parent=ss["Normal"], fontName="Helvetica-Oblique",
                           fontSize=10, textColor=GREY, leading=15, alignment=TA_CENTER),
    "H1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=18, textColor=colors.white,
                         leading=22, spaceBefore=4, spaceAfter=10, leftIndent=8,
                         backColor=NAVY, borderPadding=(7, 7, 7, 7)),
    "H2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=13.5, textColor=NAVY,
                         leading=17, spaceBefore=11, spaceAfter=4),
    "H3": ParagraphStyle("h3", fontName="Helvetica-Bold", fontSize=11, textColor=BLUE,
                         leading=14, spaceBefore=7, spaceAfter=2),
    "Body": ParagraphStyle("b", fontName="Helvetica", fontSize=10.2,
                           textColor=colors.HexColor("#1f2d3d"), leading=15.3,
                           spaceAfter=6, alignment=TA_JUSTIFY),
    "Bullet": ParagraphStyle("bu", fontName="Helvetica", fontSize=10,
                             textColor=colors.HexColor("#1f2d3d"), leading=14.5, spaceAfter=2),
    "Cap": ParagraphStyle("cap", fontName="Helvetica-Oblique", fontSize=8.6,
                          textColor=GREY, leading=11, spaceBefore=2, spaceAfter=8),
    "TblHead": ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=9.3,
                              textColor=colors.white, leading=12),
    "TblCell": ParagraphStyle("tc", fontName="Helvetica", fontSize=9.2,
                              textColor=colors.HexColor("#1f2d3d"), leading=12.4),
    "TblCellB": ParagraphStyle("tcb", fontName="Courier-Bold", fontSize=9,
                               textColor=NAVY, leading=12.4),
}


def P(t, s="Body"):
    return Paragraph(t, S[s])


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def code(src, fs=8.0):
    """Dark code box that preserves indentation (Preformatted in a table cell)."""
    pre = Preformatted(esc(src.strip("\n")), ParagraphStyle(
        "code", fontName="Courier", fontSize=fs, leading=fs * 1.32, textColor=CODEFG))
    t = Table([[pre]], colWidths=[170 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CODEBG),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LINEBEFORE", (0, 0), (0, -1), 3, ACCENT),
    ]))
    return t


def bullets(items, bullet="•"):
    return ListFlowable(
        [ListItem(P(t, "Bullet"), value=bullet, leftIndent=14) for t in items],
        bulletType="bullet", start=bullet, leftIndent=10)


def box(title, flows, bg=LIGHT, bar=BLUE):
    head = Paragraph(f"<b>{title}</b>", ParagraphStyle(
        "bh", fontName="Helvetica-Bold", fontSize=10.3, textColor=NAVY,
        leading=14, spaceAfter=3))
    t = Table([[[head] + flows]], colWidths=[168 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("LINEBEFORE", (0, 0), (0, -1), 3, bar),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    return t


def table(rows, widths):
    body = []
    for ri, row in enumerate(rows):
        cells = []
        for ci, c in enumerate(row):
            if ri == 0:
                cells.append(Paragraph(c, S["TblHead"]))
            else:
                cells.append(Paragraph(c, S["TblCellB"] if ci == 0 else S["TblCell"]))
        body.append(cells)
    t = Table(body, colWidths=widths, repeatRows=1)
    st = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
          ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7),
          ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
          ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
          ("BACKGROUND", (0, 0), (-1, 0), NAVY)]
    for ri in range(1, len(rows)):
        if ri % 2 == 0:
            st.append(("BACKGROUND", (0, ri), (-1, ri), LIGHTER))
    t.setStyle(TableStyle(st))
    return t


class Doc(BaseDocTemplate):
    def __init__(self, fn, **kw):
        super().__init__(fn, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                         topMargin=18 * mm, bottomMargin=16 * mm, **kw)
        fr = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="m")
        self.addPageTemplates([
            PageTemplate(id="cover", frames=[fr], onPage=self._cover),
            PageTemplate(id="normal", frames=[fr], onPage=self._deco),
        ])

    def _cover(self, c, d):
        c.saveState()
        c.setFillColor(NAVY)
        c.rect(0, A4[1] - 78 * mm, A4[0], 78 * mm, fill=1, stroke=0)
        c.setFillColor(ACCENT)
        c.rect(0, A4[1] - 80 * mm, A4[0], 2.2 * mm, fill=1, stroke=0)
        c.restoreState()

    def _deco(self, c, d):
        c.saveState()
        c.setStrokeColor(BORDER)
        c.setLineWidth(0.6)
        c.line(20 * mm, A4[1] - 13 * mm, A4[0] - 20 * mm, A4[1] - 13 * mm)
        c.setFont("Helvetica", 8)
        c.setFillColor(GREY)
        c.drawString(20 * mm, A4[1] - 11.5 * mm, "Clarity - Code & Architecture Guide")
        c.drawRightString(A4[0] - 20 * mm, A4[1] - 11.5 * mm, "Technical Reference")
        c.line(20 * mm, 12 * mm, A4[0] - 20 * mm, 12 * mm)
        c.drawString(20 * mm, 8.5 * mm, "Backend - Frontend - Vector DB - FastAPI")
        c.drawRightString(A4[0] - 20 * mm, 8.5 * mm, f"Page {d.page}")
        c.restoreState()


story = []

# ===== COVER =====
story.append(Spacer(1, 28 * mm))
story.append(Paragraph("CODE GUIDE", ParagraphStyle(
    "cv", fontName="Helvetica-Bold", fontSize=40, textColor=colors.white,
    alignment=TA_CENTER, leading=44)))
story.append(Spacer(1, 2 * mm))
story.append(Paragraph("Clarity RAG - Technical Deep Dive", ParagraphStyle(
    "cv2", fontName="Helvetica", fontSize=15, textColor=colors.HexColor("#bcd6ee"),
    alignment=TA_CENTER)))
story.append(Spacer(1, 40 * mm))
story.append(P("A Code-Level Walkthrough of the Whole System", "Title"))
story.append(Spacer(1, 3 * mm))
story.append(P("Backend pipeline, vector database, hybrid retrieval, the FastAPI "
               "server, and the frontend - explained with real code samples from the "
               "project and beginner-friendly commentary.", "Sub"))
story.append(Spacer(1, 12 * mm))
story.append(table([
    ["Area", "Files covered"],
    ["Configuration", "app/config.py"],
    ["Data ingestion (backend)", "app/ingest.py"],
    ["Chunking + embeddings + Vector DB", "app/chunk_embed.py"],
    ["Hybrid retrieval (semantic + BM25 + RRF)", "app/retriever.py"],
    ["RAG generation (Groq LLM)", "app/rag.py"],
    ["FastAPI web server + REST API", "app/main.py"],
    ["Frontend (web UI)", "frontend/index.html, style.css, script.js"],
    ["Evaluation (RAGAS)", "app/evaluate.py"],
], [70 * mm, 98 * mm]))
story.append(Spacer(1, 8 * mm))
story.append(P("All code shown is taken from the actual project source. Long files are "
               "shown as focused excerpts of the most important parts.", "Note"))

story.append(NextPageTemplate("normal"))
story.append(PageBreak())


def section(t):
    story.append(Paragraph(t, S["H1"]))


# =====================================================================
# 0. HOW THE CODE FITS TOGETHER
# =====================================================================
section("0.  How the Code Fits Together")
story.append(P("Before the code, here is the mental model. Each module has one job and "
               "passes a simple object to the next. The arrows show what calls what."))
story.append(code("""
config.py        -> settings + 8 curated companies (loaded everywhere)

ingest.py        -> fetch_filing(ticker)  --->  Filing(text, metadata)
                                                   |
chunk_embed.py   -> index_filing(Filing) ---> chunks ---> ChromaDB (vectors)
                                                   +------> BM25 keyword index

retriever.py     -> hybrid_search(query) ---> semantic + BM25 ---> RRF fuse
                                                   |
rag.py           -> answer_question(q) ---> retrieve ---> Groq LLM ---> answer+cites
                                                   |
main.py          -> FastAPI routes wrap the above; serves frontend/
""", fs=8.2))
story.append(P("Key design choice: <b>every layer is independently runnable</b> from the "
               "command line (each file has an <font name='Courier'>if __name__ == "
               "\"__main__\"</font> block), which makes debugging and testing each stage "
               "easy."))

# =====================================================================
# 1. CONFIG
# =====================================================================
section("1.  Configuration Layer - config.py")
story.append(P("Centralized, typed settings using <b>Pydantic Settings</b>. Values load "
               "from a <font name='Courier'>.env</font> file or environment variables, so "
               "secrets never live in code. A single cached <font name='Courier'>settings"
               "</font> object is imported everywhere."))
story.append(code('''
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_DIR / ".env",
                                      env_file_encoding="utf-8", extra="ignore")
    # secrets
    groq_api_key: str   = Field(default="", alias="GROQ_API_KEY")
    sec_user_agent: str = Field(default="", alias="SEC_USER_AGENT")
    # models
    groq_model: str       = Field(default="llama-3.3-70b-versatile", alias="GROQ_MODEL")
    embedding_model: str  = Field(default="BAAI/bge-small-en-v1.5", alias="EMBEDDING_MODEL")
    # retrieval / chunking knobs
    top_k: int        = Field(default=5,    alias="TOP_K")
    chunk_size: int   = Field(default=1000, alias="CHUNK_SIZE")
    chunk_overlap: int= Field(default=150,  alias="CHUNK_OVERLAP")
'''))
story.append(P("Coding patterns to notice / explain in an interview:"))
story.append(bullets([
    "<b>12-factor config</b> - configuration comes from the environment, not hard-coded.",
    "<b>Type-safe</b> - Pydantic validates types and gives clear errors on bad values.",
    "<b>Derived paths</b> - properties like <font name='Courier'>chroma_path</font> build "
    "and auto-create folders (<font name='Courier'>mkdir(parents=True, exist_ok=True)</font>).",
    "<b>@lru_cache</b> on <font name='Courier'>get_settings()</font> means it is parsed once.",
]))
story.append(box("The curated companies dictionary", [
    P("Eight popular tickers are pre-mapped to their permanent SEC CIK IDs so they can be "
      "fetched instantly and offline-resolved:", "Body"),
    code('''
DEFAULT_COMPANIES = {
    "AAPL": {"name": "Apple Inc.",            "cik": "0000320193"},
    "MSFT": {"name": "Microsoft Corporation", "cik": "0000789019"},
    "NVDA": {"name": "NVIDIA Corporation",    "cik": "0001045810"},
    # ... AMZN, GOOGL, META, TSLA, NFLX
}''', fs=8),
])])

# =====================================================================
# 2. INGEST (BACKEND)
# =====================================================================
section("2.  Data Ingestion (Backend) - ingest.py")
story.append(P("Fetches filings from the free <b>SEC EDGAR</b> API, extracts clean text, "
               "and saves them. The unit of data is a simple <b>dataclass</b> so the rest "
               "of the system doesn't care where data came from."))
story.append(Paragraph("The Filing data model", S["H3"]))
story.append(code('''
@dataclass
class Filing:
    ticker: str
    company: str
    cik: str
    form: str            # "10-K" or "10-Q"
    filing_date: str     # YYYY-MM-DD
    accession: str
    source_url: str
    text: str

    def metadata(self) -> dict:
        d = asdict(self); d.pop("text")   # everything except the heavy body
        return d
'''))
story.append(Paragraph("Polite HTTP with a required User-Agent + retries", S["H3"]))
story.append(P("SEC requires a descriptive User-Agent and rate-limits clients. The helper "
               "adds headers, retries 3 times with backoff, and sleeps between calls."))
story.append(code('''
def _headers() -> dict:
    settings.require_user_agent()
    return {"User-Agent": settings.sec_user_agent, "Accept-Encoding": "gzip, deflate"}

def _get(url: str) -> requests.Response:
    for attempt in range(3):
        try:
            resp = requests.get(url, headers=_headers(), timeout=30)
            resp.raise_for_status()
            time.sleep(0.2)            # be polite to SEC servers
            return resp
        except requests.RequestException as exc:
            time.sleep(1.0 * (attempt + 1))   # backoff, then retry
    raise RuntimeError(f"Failed to fetch {url}")
'''))
story.append(Paragraph("HTML -> clean text with BeautifulSoup", S["H3"]))
story.append(code(r'''
def _html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "head", "title", "meta", "link"]):
        tag.decompose()                       # drop non-content
    text = soup.get_text(separator="\n")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    text = "\n".join(lines)
    return re.sub(r"[ \t]{2,}", " ", text)    # collapse whitespace
'''))
story.append(box("Why a dataclass + save-to-disk design?", [P(
    "Decoupling ingestion from indexing means you can re-index without re-downloading, "
    "swap in another data source (e.g. PDF reports) by producing the same "
    "<font name='Courier'>Filing</font> shape, and inspect saved <font name='Courier'>"
    ".txt</font>/<font name='Courier'>.json</font> files for debugging.", "Body")])])

# =====================================================================
# 3. CHUNK + EMBED + VECTOR DB
# =====================================================================
section("3.  Chunking, Embeddings &amp; the Vector DB - chunk_embed.py")

story.append(Paragraph("3.1  Chunking - overlapping word windows", S["H2"]))
story.append(P("A whole filing is too large for one embedding. We slide a window of "
               "<font name='Courier'>chunk_size</font> words with <font name='Courier'>"
               "overlap</font> so context isn't cut at boundaries."))
story.append(code('''
def chunk_text(text, chunk_size=None, overlap=None) -> list[str]:
    chunk_size = chunk_size or settings.chunk_size      # 1000 words
    overlap    = overlap    or settings.chunk_overlap   # 150 words
    words = text.split()
    step = max(1, chunk_size - overlap)                 # advance 850 words
    chunks = []
    for start in range(0, len(words), step):
        window = words[start : start + chunk_size]
        chunk = " ".join(window).strip()
        if len(chunk) > 50:                             # skip tiny tail chunks
            chunks.append(chunk)
        if start + chunk_size >= len(words):
            break
    return chunks
'''))

story.append(Paragraph("3.2  Embeddings + Vector DB (ChromaDB)", S["H2"]))
story.append(P("ChromaDB stores each chunk together with its embedding vector. We attach a "
               "local <b>sentence-transformers</b> embedding function, so Chroma embeds "
               "automatically on insert and on query - no API calls, no cost."))
story.append(code('''
import chromadb
from chromadb.utils import embedding_functions

def get_embedding_function():            # local model, cached singleton
    return embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=settings.embedding_model)        # BAAI/bge-small-en-v1.5

def get_client() -> chromadb.ClientAPI:  # persistent = saved to disk
    return chromadb.PersistentClient(path=str(settings.chroma_path))

def get_collection():
    return get_client().get_or_create_collection(
        name="filings",
        embedding_function=get_embedding_function(),
        metadata={"hnsw:space": "cosine"})    # cosine similarity (HNSW index)
'''))
story.append(box("Vector DB concepts in this code", [
    bullets([
        "<b>PersistentClient</b> - vectors are written to <font name='Courier'>data/chroma/"
        "</font> (a SQLite file), so the index survives restarts.",
        "<b>Embedding function on the collection</b> - Chroma calls it for you; you pass "
        "plain text, it stores vectors.",
        "<b>hnsw:space = cosine</b> - HNSW is the fast approximate-nearest-neighbour "
        "algorithm; cosine measures angle (meaning) similarity between vectors.",
        "<b>Metadata per vector</b> - ticker, form, date, chunk_index - used later to "
        "filter by company and to build citations.",
    ]),
]))
story.append(Paragraph("3.3  Indexing a filing with upsert (no duplicates)", S["H3"]))
story.append(code('''
def index_filing(filing: Filing) -> int:
    collection = get_collection()
    chunks = chunk_text(filing.text)
    ids   = [f"{filing.ticker}_{filing.form}_{filing.filing_date}_{i}"
             for i in range(len(chunks))]
    metadatas = [{**filing.metadata(), "chunk_index": i} for i in range(len(chunks))]

    for s in range(0, len(chunks), 128):          # batch to bound memory
        collection.upsert(ids=ids[s:s+128],
                          documents=chunks[s:s+128],
                          metadatas=metadatas[s:s+128])
    return len(chunks)
'''))
story.append(P("<b>upsert</b> (update-or-insert) keyed by a deterministic id means "
               "re-running indexing is safe - it overwrites instead of duplicating."))

story.append(Paragraph("3.4  The BM25 keyword index", S["H2"]))
story.append(P("Alongside the vectors, a classic keyword index is built over the same "
               "chunks and pickled to disk so the retriever can load it instantly."))
story.append(code(r'''
from rank_bm25 import BM25Okapi
_TOKEN_RE = re.compile(r"[A-Za-z0-9]+")

def tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())

def build_bm25_index() -> int:
    data = get_collection().get(include=["documents", "metadatas"])
    tokenized = [tokenize(doc) for doc in data["documents"]]
    bm25 = BM25Okapi(tokenized)
    payload = {"bm25": bm25, "ids": data["ids"],
               "documents": data["documents"], "metadatas": data["metadatas"]}
    with open(settings.bm25_path, "wb") as fh:
        pickle.dump(payload, fh)        # -> data/bm25_index.pkl
    return len(data["documents"])
'''))

# =====================================================================
# 4. RETRIEVER
# =====================================================================
section("4.  Hybrid Retrieval - retriever.py")
story.append(P("The heart of search quality: run <b>semantic</b> (vector) and <b>BM25</b> "
               "(keyword) retrieval, then merge their rankings with <b>Reciprocal Rank "
               "Fusion (RRF)</b>."))

story.append(Paragraph("4.1  Semantic search (ChromaDB query)", S["H3"]))
story.append(code('''
def semantic_search(query, k, ticker=None) -> list[dict]:
    res = get_collection().query(
        query_texts=[query], n_results=k,
        where={"ticker": ticker.upper()} if ticker else None,  # optional filter
        include=["documents", "metadatas", "distances"])
    return [{"id": cid, "text": res["documents"][0][i],
             "metadata": res["metadatas"][0][i]}
            for i, cid in enumerate(res["ids"][0])]
'''))

story.append(Paragraph("4.2  BM25 keyword search", S["H3"]))
story.append(code('''
def keyword_search(query, k, ticker=None) -> list[dict]:
    payload = _load_bm25()                       # cached pickle
    scores = payload["bm25"].get_scores(tokenize(query))
    order  = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
    hits, want = [], (ticker.upper() if ticker else None)
    for idx in order:
        if want and payload["metadatas"][idx].get("ticker") != want: continue
        if scores[idx] <= 0: break
        hits.append({"id": payload["ids"][idx],
                     "text": payload["documents"][idx],
                     "metadata": payload["metadatas"][idx]})
        if len(hits) >= k: break
    return hits
'''))

story.append(Paragraph("4.3  Reciprocal Rank Fusion (the key algorithm)", S["H2"]))
story.append(P("Each retriever returns a ranked list. RRF gives every document a score of "
               "<font name='Courier'>1 / (k + rank)</font> from each list it appears in, "
               "then sorts by the summed score. <font name='Courier'>k = 60</font> is the "
               "value from the original RRF paper. It is <b>scale-free</b>: we never "
               "compare a cosine distance to a BM25 score directly."))
story.append(code('''
RRF_K = 60

def hybrid_search(query, k=None, ticker=None, candidate_k=None):
    k = k or settings.top_k
    candidate_k = candidate_k or max(k * 4, 20)        # pull more, then fuse
    semantic = semantic_search(query, candidate_k, ticker)
    keyword  = keyword_search(query, candidate_k, ticker)

    fused = {}
    def _ingest(hits, which):
        for rank, hit in enumerate(hits):
            chunk = fused.setdefault(hit["id"], RetrievedChunk(
                id=hit["id"], text=hit["text"], metadata=hit["metadata"]))
            chunk.score += 1.0 / (RRF_K + rank + 1)    # <-- RRF formula
            if which == "semantic": chunk.semantic_rank = rank + 1
            else:                   chunk.keyword_rank  = rank + 1
    _ingest(semantic, "semantic")
    _ingest(keyword,  "keyword")

    return sorted(fused.values(), key=lambda c: c.score, reverse=True)[:k]
'''))
story.append(box("Interview soundbite", [P(
    "\"I pull 4x k candidates from each retriever, fuse with RRF (k=60), and keep the top "
    "k. Because RRF works on ranks, not raw scores, I avoid the apples-to-oranges problem "
    "of comparing cosine similarity to BM25 weights.\"", "Body")])])

# =====================================================================
# 5. RAG / GENERATION
# =====================================================================
section("5.  RAG Generation (Groq LLM) - rag.py")
story.append(P("Turns retrieved chunks into a grounded, cited answer. Three parts: a "
               "strict <b>system prompt</b>, a <b>numbered context</b> block, and the "
               "<b>Groq</b> chat call."))

story.append(Paragraph("5.1  The anti-hallucination system prompt", S["H3"]))
story.append(code(r'''
SYSTEM_PROMPT = (
  "You are Clarity, a precise financial-filings analyst. You answer questions "
  "strictly using the provided excerpts from SEC filings (10-K / 10-Q).\n\n"
  "Rules:\n"
  "1. Use ONLY the information in the numbered context. Do not use outside "
  "knowledge or make up figures.\n"
  "2. Cite every claim with the bracketed source number(s), e.g. '...$29.9B [2].'\n"
  "3. If the context does not contain the answer, say so plainly. Do not guess.\n"
  "4. Be concise and factual. Prefer exact numbers, dates, and terms.")
'''))

story.append(Paragraph("5.2  Build numbered context + call Groq", S["H3"]))
story.append(code(r'''
def _build_context(chunks) -> str:
    blocks = [f"[{i}] Source: {c.citation()}\n{c.text}"
              for i, c in enumerate(chunks, 1)]
    return "\n\n---\n\n".join(blocks)

completion = client.chat.completions.create(
    model=settings.groq_model,                 # llama-3.3-70b-versatile
    messages=[{"role": "system", "content": SYSTEM_PROMPT},
              {"role": "user",   "content": user_prompt}],
    temperature=0.1,                            # low = factual, deterministic
    max_tokens=1024)
answer = completion.choices[0].message.content.strip()
'''))

story.append(Paragraph("5.3  Structured sources for the UI", S["H3"]))
story.append(P("Every retrieved chunk becomes a <font name='Courier'>Source</font> object "
               "(number, citation label, ticker, date, live SEC URL, excerpt) so the "
               "frontend can render clickable, verifiable citations."))
story.append(code('''
sources = [Source(n=i, citation=c.citation(),
                  ticker=c.metadata.get("ticker",""),
                  form=c.metadata.get("form",""),
                  filing_date=c.metadata.get("filing_date",""),
                  source_url=c.metadata.get("source_url",""),
                  excerpt=c.text[:300].strip())
           for i, c in enumerate(chunks, 1)]
'''))

story.append(Paragraph("5.4  On-demand ingestion (smart coverage)", S["H3"]))
story.append(P("If you ask about a company that isn't indexed yet, the system fetches and "
               "indexes it on the fly, then caches it - balancing latency, cost, coverage."))
story.append(code('''
def _ensure_indexed(ticker: str) -> bool:
    existing = get_collection().get(where={"ticker": ticker.upper()}, limit=1)
    if existing["ids"]:
        return False                       # already indexed -> instant
    filing = ingest_company(ticker, form="10-K")
    index_filing(filing); build_bm25_index(); reload_bm25()
    return True                            # fetched + indexed just now
'''))

# =====================================================================
# 6. FASTAPI
# =====================================================================
section("6.  FastAPI Web Server &amp; REST API - main.py")
story.append(P("Exposes the pipeline as a small JSON API and serves the frontend. Uses "
               "<b>Pydantic models</b> for automatic request validation and "
               "auto-generated docs at <font name='Courier'>/docs</font>."))

story.append(Paragraph("6.1  App setup + validated request models", S["H3"]))
story.append(code('''
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Clarity - Financial Filings Q&A", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])

class AskRequest(BaseModel):
    question: str = Field(..., min_length=3)
    ticker: Optional[str] = Field(None)
    k: Optional[int] = Field(None, ge=1, le=20)   # validated bounds
'''))

story.append(Paragraph("6.2  The two main endpoints", S["H3"]))
story.append(code('''
@app.post("/api/ask")
def ask(req: AskRequest) -> dict:
    try:
        resp = answer_question(req.question, ticker=req.ticker, k=req.k)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    return resp.to_dict()

@app.post("/api/ingest")
def ingest(req: IngestRequest) -> dict:
    filing = ingest_company(req.ticker, form=req.form)
    n = index_filing(filing); build_bm25_index(); reload_bm25()
    return {"ticker": filing.ticker, "chunks_indexed": n,
            "source_url": filing.source_url}
'''))
story.append(P("Other routes: <font name='Courier'>GET /api/health</font> (status + key "
               "checks), <font name='Courier'>/api/companies</font> (curated + indexed), "
               "<font name='Courier'>/api/stats</font> (chunk count)."))

story.append(Paragraph("6.3  Serving the frontend", S["H3"]))
story.append(code('''
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

@app.get("/")
def index() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")

# mounted LAST so /api/* routes take precedence over static files
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="static")
'''))
story.append(box("Security note that is in the code", [P(
    "The app ships <b>without authentication</b> on purpose - it's for local single-user "
    "use. CORS is wide open for demo convenience. Before any public deployment you must "
    "add auth, rate limiting, and stricter input validation. Stating this clearly is good "
    "engineering hygiene.", "Body")], bg=colors.HexColor("#fff6e9"),
    bar=colors.HexColor("#e0922f")))

# =====================================================================
# 7. FRONTEND
# =====================================================================
section("7.  Frontend - index.html / style.css / script.js")
story.append(P("A dependency-free single-page app (no React, no build step). It talks to "
               "the FastAPI backend with <font name='Courier'>fetch()</font> and renders "
               "answers with clickable citation chips."))

story.append(Paragraph("7.1  Asking a question (fetch the API)", S["H3"]))
story.append(code('''
async function askQuestion(question) {
  addUserMessage(question);
  addTyping();
  const r = await fetch(`/api/ask`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, ticker: activeTicker || null }),
  });
  const d = await r.json();
  addBotMessage(d);          // render answer + sources
  loadCompanies();           // an on-demand ingest may have added a company
}
''', fs=8))

story.append(Paragraph("7.2  Safe markdown + clickable citations", S["H3"]))
story.append(P("Answers are <b>HTML-escaped first</b> (to prevent injection), then a tiny "
               "renderer adds bold, code, lists, and turns <font name='Courier'>[1]</font> "
               "into clickable chips."))
story.append(code(r'''
function renderAnswer(text) {
  let html = escapeHtml(text);                       // escape FIRST (safety)
  html = html.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  html = html.replace(/`([^`]+?)`/g, "<code>$1</code>");
  // [1] or [1, 2] -> clickable citation chips
  html = html.replace(/\[(\d+(?:\s*,\s*\d+)*)\]/g, (m, nums) =>
    nums.split(",").map(n =>
      `<a class="cite" data-src="${n.trim()}">${n.trim()}</a>`).join(""));
  return html;   // (then split into <p>/<ul> blocks)
}
''', fs=8))
story.append(P("Clicking a citation scrolls to its source card and flashes it - connecting "
               "each claim to the exact filing excerpt and a live SEC.gov link."))

story.append(Paragraph("7.3  Live status polling", S["H3"]))
story.append(code('''
async function checkHealth() {
  const d = await (await fetch(`/api/health`)).json();
  el("status-dot").className = "status-dot " + (d.groq_key_set ? "ok" : "err");
  el("model-badge").textContent = d.model || "-";
}
checkHealth();
setInterval(checkHealth, 30000);   // re-check every 30s
''', fs=8))

# =====================================================================
# 8. EVALUATION
# =====================================================================
section("8.  Evaluation Pipeline - evaluate.py (RAGAS)")
story.append(P("Measures answer quality with <b>RAGAS</b>, wired to the free Groq judge "
               "and local embeddings so evaluation also costs $0."))
story.append(code('''
def _get_evaluator_models():
    from langchain_groq import ChatGroq
    from langchain_huggingface import HuggingFaceEmbeddings
    from ragas.llms import LangchainLLMWrapper
    from ragas.embeddings import LangchainEmbeddingsWrapper
    llm = ChatGroq(model=settings.groq_model,
                   api_key=settings.groq_api_key, temperature=0.0)
    embeddings = HuggingFaceEmbeddings(model_name=settings.embedding_model)
    return LangchainLLMWrapper(llm), LangchainEmbeddingsWrapper(embeddings)

# build samples by actually running the pipeline, then score:
result = evaluate(dataset=dataset,
    metrics=[faithfulness, answer_relevancy, context_precision, context_recall],
    llm=evaluator_llm, embeddings=evaluator_embeddings)
'''))
story.append(table([
    ["Metric", "What it checks"],
    ["faithfulness", "Is every claim supported by the retrieved context? (anti-hallucination)"],
    ["answer_relevancy", "Does the answer actually address the question?"],
    ["context_precision", "Are the retrieved chunks relevant (signal vs noise)?"],
    ["context_recall", "Did retrieval surface everything needed (vs a reference answer)?"],
], [44 * mm, 124 * mm]))

# =====================================================================
# 9. PATTERNS SUMMARY
# =====================================================================
section("9.  Coding Patterns &amp; Techniques Used (Quick Reference)")
story.append(table([
    ["Pattern / technique", "Where", "Why it matters"],
    ["Cached singletons (lazy init)", "embed fn, Chroma, Groq clients",
     "Expensive objects created once, reused"],
    ["Dataclasses for data models", "Filing, RetrievedChunk, Source",
     "Clear, lightweight, self-documenting data"],
    ["Pydantic Settings (.env)", "config.py", "Type-safe config, secrets out of code"],
    ["Pydantic request models", "FastAPI endpoints", "Automatic validation + API docs"],
    ["Upsert with deterministic ids", "chunk_embed.py", "Idempotent re-indexing, no dupes"],
    ["Batching", "upsert in 128s", "Bounded memory on large filings"],
    ["Retry + backoff + rate-limit", "ingest._get", "Robust, polite network calls"],
    ["Escape-then-render", "frontend renderAnswer", "Prevents HTML/script injection"],
    ["Separation of concerns", "one job per module", "Testable, swappable, debuggable"],
    ["CLI entrypoints per module", "__main__ blocks", "Run/debug each stage in isolation"],
], [50 * mm, 56 * mm, 62 * mm]))

story.append(Spacer(1, 8 * mm))
story.append(HRFlowable(width="100%", thickness=1, color=BORDER))
story.append(Spacer(1, 3 * mm))
story.append(P("Clarity - Code &amp; Architecture Guide. All snippets are real excerpts "
               "from the project source (app/ and frontend/). License: MIT.", "Note"))

# build
Doc(OUTPUT).build(story)
print(f"Wrote {OUTPUT}")
